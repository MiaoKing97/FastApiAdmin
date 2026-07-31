<template>
  <div class="fa-full-height">
    <FaSearchBarWithAudit
      v-show="showSearchBar"
      v-model="searchForm"
      :items="searchItems"
      :is-expand="false"
      @search="handleSearchBarSearch"
      @reset="onResetSearch"
    />

    <ElAlert
      class="bailian-app-tip"
      type="info"
      :closable="true"
      show-icon
      title="如何查看详情、复制对外令牌？"
    >
      <template #default>
        <ol class="bailian-app-tip-list">
          <li>在下方表格<strong>向右滑动</strong>（或拉宽窗口），找到最右侧<strong>「操作」</strong>列。</li>
          <li>点击<strong>眼睛图标</strong>（详情）打开弹窗，可「复制对外令牌」「测试百炼连接」。</li>
          <li>「对外令牌」列也可直接看到一长串字符（与详情里相同）。</li>
          <li>
            <strong>white_api_list</strong>：仅当系统参数里<strong>演示模式 demo_enable = true</strong> 时，才需要在
            【系统管理 → 参数设置】搜索 <code>white_api_list</code>，在 JSON 数组里加上
            <code>/api/v1/bailian/open/ask</code> 和 <code>/api/v1/bailian/open/stream</code>。
            演示模式关闭时，对外接口<strong>不用</strong>改白名单。
          </li>
        </ol>
      </template>
    </ElAlert>

    <ElCard shadow="hover" class="fa-table-card" :style="{ 'margin-top': showSearchBar ? '12px' : '0' }">
      <FaTableHeader v-model:showSearchBar="showSearchBar" :loading="loading" @refresh="refreshData">
        <template #left>
          <FaTableHeaderLeft
            :remove-ids="selectedIds"
            :perm-create="['module_bailian:app:create']"
            :perm-delete="['module_bailian:app:delete']"
            :perm-patch="['module_bailian:app:patch']"
            :delete-loading="batchDeleting"
            @add="openDialog('add')"
            @delete="handleBatchDelete"
            @more="runBatchStatus"
          />
        </template>
      </FaTableHeader>

      <FaTable
        :loading="loading"
        :data="data"
        :columns="columns"
        :pagination="pagination"
        @selection-change="onTableSelectionChange"
        @pagination:size-change="handleSizeChange"
        @pagination:current-change="handleCurrentChange"
      />
    </ElCard>

    <FaDialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="640px"
      :form-mode="dialogType === 'add' ? 'create' : 'update'"
      :confirm-loading="submitLoading"
      @cancel="dialogVisible = false"
      @confirm="handleSubmit"
    >
      <FaForm
        ref="formRef"
        v-model="formData"
        v-loading="editFormLoading"
        :items="formItems"
        :rules="rules"
        label-width="110px"
        :span="24"
        :show-reset="false"
        :show-submit="false"
      >
        <template #stream_enabled>
          <ElSwitch v-model="formData.stream_enabled" active-text="启用" inactive-text="关闭" />
        </template>
        <template #default_parameters>
          <div class="parameter-editor">
            <div class="biz-params-enable-row">
              <span>百炼应用是否使用 <code>input.biz_params</code></span>
              <ElSwitch
                v-model="bizParamsEnabled"
                active-text="需要"
                inactive-text="不需要"
              />
            </div>
            <p v-if="!bizParamsEnabled" class="parameter-tip no-biz-tip">
              与阿里云控制台一致：若应用<strong>没有</strong>配置业务变量，请保持「不需要」。对外调用只需
              <code>question</code>，不要传 <code>biz_params</code>。
            </p>
            <template v-else>
            <div v-for="(item, index) in parameterRows" :key="index" class="parameter-row parameter-row--schema">
              <ElInput v-model="item.key" placeholder="百炼 biz_params 字段名，如 isJqr" clearable />
              <ElInput v-model="item.label" placeholder="显示名称（可选）" clearable />
              <ElInput
                v-model="item.test_placeholder"
                placeholder="测试占位（可选，仅智能对话预填）"
                clearable
              />
              <ElSelect v-model="item.type" class="parameter-type">
                <ElOption label="文本" value="string" />
                <ElOption label="数字" value="number" />
                <ElOption label="布尔" value="boolean" />
                <ElOption label="JSON" value="json" />
              </ElSelect>
              <ElButton type="danger" link @click="removeParameterRow(index)">删除</ElButton>
            </div>
            <ElButton type="primary" plain @click="addParameterRow">新增字段</ElButton>
            <div class="parameter-tip">
              只声明字段与类型；<strong>测试占位</strong>可选，仅在「智能对话」里预填方便自测，不会作为对外固定值。第三方仍在
              <code>biz_params</code> 里传变量。
            </div>
            </template>
          </div>
        </template>
        <template #status>
          <ElRadioGroup v-model="formData.status">
            <ElRadio value="0">启用</ElRadio>
            <ElRadio value="1">停用</ElRadio>
          </ElRadioGroup>
        </template>
      </FaForm>
    </FaDialog>

    <FaDialog v-model="detailVisible" title="应用详情" width="720px" form-mode="detail" @confirm="detailVisible = false">
      <FaDescriptions :column="1" :data="detailData" :items="detailItems" />
      <div class="open-api-tip">
        <div class="open-api-title">对外中转调用</div>
        <p>第三方使用「对外令牌」调用平台，由平台转发百炼并记录次数（source=api）。</p>
        <pre class="open-api-code">{{ openApiExample }}</pre>
        <p class="open-api-note">
          演示模式开启时，在参数设置中编辑 <strong>white_api_list</strong>，在 JSON 数组末尾追加两条路径（注意逗号）：
          <code>/api/v1/bailian/open/ask</code>、<code>/api/v1/bailian/open/stream</code>
        </p>
      </div>
      <div class="token-actions">
        <ElButton type="primary" @click="copyAccessToken">复制对外令牌</ElButton>
        <ElButton type="success" :loading="connectionTesting" @click="handleTestConnection">
          测试百炼连接
        </ElButton>
        <ElButton type="warning" :loading="regenerating" @click="handleRegenerateToken">
          重新生成对外令牌
        </ElButton>
      </div>
    </FaDialog>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "BailianApp", inheritAttrs: false });

import { computed, h, onActivated, reactive, ref } from "vue";
import { ElButton, ElMessage, ElMessageBox, type FormRules } from "element-plus";
import BailianAppAPI, { type BailianAppForm, type BailianAppTable } from "@/api/module_bailian/app";
import { useTable } from "@/hooks";
import { useAuth } from "@/hooks/core/useAuth";
import { useTableSelection } from "@/hooks/core/useTableSelection";
import { cleanEmptyArrayParams } from "@/utils/query";
import type { ColumnOption } from "@/types/component";
import { renderTableOperationCell, type TableOperationAction } from "@utils";

const { hasAuth } = useAuth();

const showSearchBar = ref(true);
const searchForm = ref({ name: "", app_id: "", status: "" });
const dialogVisible = ref(false);
const detailVisible = ref(false);
const dialogType = ref<"add" | "edit">("add");
const submitLoading = ref(false);
const editFormLoading = ref(false);
const batchDeleting = ref(false);
const regenerating = ref(false);
const connectionTesting = ref(false);
const formRef = ref();
const editId = ref<number>();
const detailData = ref<BailianAppTable>({});
/** 详情里 default_parameters 展示为文本，示例请求仍用原始 schema */
const detailParamsRaw = ref<Record<string, unknown>>({});

type ParameterType = "string" | "number" | "boolean" | "json";
type ParameterRow = { key: string; type: ParameterType; label: string; test_placeholder: string };

const BIZ_SCHEMA_META = "__meta";
const BIZ_SCHEMA_VERSION = "biz_schema_v1";
const BIZ_ENABLED_KEY = "__biz_params_enabled";

const bizParamsEnabled = ref(false);

function parseBizParamsEnabled(raw?: Record<string, unknown> | null): boolean {
  if (!raw || typeof raw !== "object") return false;
  if (raw[BIZ_SCHEMA_META] === BIZ_SCHEMA_VERSION) {
    if (typeof raw[BIZ_ENABLED_KEY] === "boolean") return raw[BIZ_ENABLED_KEY];
    return Array.isArray(raw.fields) && raw.fields.length > 0;
  }
  const rows = Object.keys(raw).filter((k) => !k.startsWith("__"));
  return rows.length > 0;
}

function parseStoredParameters(raw?: Record<string, unknown> | null): ParameterRow[] {
  if (!raw || typeof raw !== "object") return [];
  if (raw[BIZ_SCHEMA_META] === BIZ_SCHEMA_VERSION && Array.isArray(raw.fields)) {
    return (raw.fields as Record<string, unknown>[]).map((f) => ({
      key: String(f.key || ""),
      type: (f.type as ParameterType) || "string",
      label: String(f.label || f.key || ""),
      test_placeholder: f.test_placeholder != null ? String(f.test_placeholder) : "",
    }));
  }
  return Object.entries(raw)
    .filter(([k]) => !k.startsWith("__"))
    .map(([key, value]) => {
      let type: ParameterType = "string";
      if (typeof value === "boolean") type = "boolean";
      else if (typeof value === "number") type = "number";
      else if (value && typeof value === "object") type = "json";
      return { key, type, label: key, test_placeholder: "" };
    });
}

function buildParameterSchema(): Record<string, unknown> {
  const fields = parameterRows.value
    .map((item) => {
      const key = item.key.trim();
      if (!key) return null;
      const field: Record<string, unknown> = {
        key,
        type: item.type,
        label: (item.label || item.key).trim() || key,
      };
      const ph = item.test_placeholder?.trim();
      if (ph) field.test_placeholder = ph;
      return field;
    })
    .filter((f): f is Record<string, unknown> => f !== null);
  return {
    [BIZ_SCHEMA_META]: BIZ_SCHEMA_VERSION,
    [BIZ_ENABLED_KEY]: bizParamsEnabled.value,
    fields: bizParamsEnabled.value ? fields : [],
  };
}

function formatParametersForDetail(raw?: Record<string, unknown> | null): string {
  if (!parseBizParamsEnabled(raw)) return "不需要 biz_params（仅传 question 即可）";
  const rows = parseStoredParameters(raw);
  if (!rows.length) return "已启用 biz_params，但未配置字段名";
  return rows
    .map((r) => {
      const head = `${r.key}（${r.type}）${r.label && r.label !== r.key ? ` · ${r.label}` : ""}`;
      return r.test_placeholder?.trim() ? `${head}\n  测试占位: ${r.test_placeholder}` : head;
    })
    .join("\n");
}

const parameterRows = ref<ParameterRow[]>([]);

const formData = ref<BailianAppForm>({
  name: "",
  app_id: "",
  api_key: "",
  icon: "",
  default_parameters: {},
  retry_times: 2,
  request_timeout: 120,
  stream_enabled: true,
  status: "0",
  description: "",
});

const searchItems = [
  { label: "智能体名称", key: "name", type: "input" as const },
  { label: "百炼App ID", key: "app_id", type: "input" as const },
  {
    label: "状态",
    key: "status",
    type: "select" as const,
    props: {
      options: [
        { label: "启用", value: "0" },
        { label: "停用", value: "1" },
      ],
    },
  },
];

const rules = computed<FormRules>(() => ({
  name: [{ required: true, message: "请输入智能体名称", trigger: "blur" }],
  app_id: [{ required: true, message: "请输入百炼 App ID", trigger: "blur" }],
  api_key:
    dialogType.value === "add"
      ? [{ required: true, message: "请输入 API Key", trigger: "blur" }]
      : [],
}));

const formItems = computed(() => [
  { label: "智能体名称", key: "name", type: "input" as const },
  { label: "百炼 App ID", key: "app_id", type: "input" as const },
  {
    label: "API Key",
    key: "api_key",
    type: "input" as const,
    props: {
      type: dialogType.value === "edit" ? "password" : "text",
      placeholder: dialogType.value === "edit" ? "留空则不修改" : "百炼 API Key",
    },
  },
  { label: "图标URL", key: "icon", type: "input" as const },
  {
    label: "重试次数",
    key: "retry_times",
    type: "input-number" as const,
    props: { min: 0, max: 5, controlsPosition: "right" },
  },
  {
    label: "超时时间",
    key: "request_timeout",
    type: "input-number" as const,
    props: { min: 10, max: 300, controlsPosition: "right" },
  },
  { label: "流式响应", key: "stream_enabled", type: "slot" as const },
  { label: "业务参数字段", key: "default_parameters", type: "slot" as const },
  { label: "状态", key: "status", type: "slot" as const },
  { label: "描述", key: "description", type: "textarea" as const },
]);

const detailItems = [
  { label: "智能体名称", prop: "name" },
  { label: "百炼 App ID", prop: "app_id" },
  { label: "API Key", prop: "api_key" },
  { label: "对外令牌", prop: "access_token" },
  { label: "业务参数字段", prop: "default_parameters" },
  { label: "重试次数", prop: "retry_times" },
  { label: "超时时间(秒)", prop: "request_timeout" },
  { label: "流式响应", prop: "stream_enabled" },
  { label: "状态", prop: "status" },
  { label: "描述", prop: "description" },
  { label: "创建时间", prop: "created_time" },
];

const { selectedRows, selectedIds, onTableSelectionChange, clearSelection } =
  useTableSelection<BailianAppTable>();

const {
  data,
  loading,
  pagination,
  getData,
  replaceSearchParams,
  resetSearchParams,
  handleSizeChange,
  handleCurrentChange,
  refreshData,
} = useTable({
  core: {
    apiFn: BailianAppAPI.getAppList,
    apiParams: {
      page_no: 1,
      page_size: 10,
    },
    paginationKey: {
      current: "page_no",
      size: "page_size",
    },
  },
});

type BailianAppSearchForm = {
  name?: string;
  app_id?: string;
  status?: string;
};

function normalizeQuery(params: Record<string, unknown>): BailianAppSearchForm {
  return cleanEmptyArrayParams({ ...params }, ["created_time"]) as BailianAppSearchForm;
}

async function handleSearchBarSearch(params: BailianAppSearchForm) {
  replaceSearchParams(normalizeQuery(params as Record<string, unknown>) as any);
  getData();
}

async function onResetSearch() {
  searchForm.value = { name: "", app_id: "", status: "" };
  await resetSearchParams();
}

const dialogTitle = computed(() => (dialogType.value === "add" ? "新增应用" : "编辑应用"));

const openApiExample = computed(() => {
  const token = detailData.value.access_token || "<对外令牌>";
  const needBiz = parseBizParamsEnabled(detailParamsRaw.value);
  const fields = parseStoredParameters(detailParamsRaw.value);
  const bizExample =
    fields.length >= 1
      ? fields
          .slice(0, 2)
          .map((f) => `    "${f.key}": "${f.test_placeholder?.trim() || "值"}"`)
          .join(",\n")
      : '    "字段名": "值"';
  const body = needBiz
    ? `{
  "question": "你好",
  "caller": "your-bot",
  "biz_params": {
${bizExample}
  }
}`
    : `{
  "question": "你好",
  "caller": "your-bot"
}`;
  return `POST /api/v1/bailian/open/ask
X-App-Token: ${token}
Content-Type: application/json

${body}`;
});

const columns = reactive([
  { type: "selection", width: 50 },
  { label: "ID", prop: "id", width: 70 },
  { label: "智能体名称", prop: "name", minWidth: 120 },
  { label: "百炼 App ID", prop: "app_id", minWidth: 160 },
  { label: "API Key", prop: "api_key", minWidth: 140 },
  {
    label: "对外令牌",
    prop: "access_token",
    minWidth: 120,
    formatter: (row: BailianAppTable) =>
      row.access_token
        ? h(
            ElButton,
            { type: "primary", link: true, onClick: () => copyTokenFromTable(row.access_token) },
            () => "点击复制"
          )
        : "—",
  },
  {
    label: "状态",
    prop: "status",
    width: 80,
    formatter: (row: BailianAppTable) => (row.status === "0" ? "启用" : "停用"),
  },
  { label: "创建时间", prop: "created_time", minWidth: 160 },
  {
    label: "操作",
    prop: "operation",
    width: 140,
    fixed: "right",
    formatter: (row: BailianAppTable) => {
      const actions: TableOperationAction[] = [
        {
          key: "detail",
          label: "详情",
          artType: "view",
          perm: "module_bailian:app:detail",
          run: () => openDetail(row.id!),
        },
        {
          key: "edit",
          label: "编辑",
          artType: "edit",
          perm: "module_bailian:app:update",
          run: () => openDialog("edit", row),
        },
        {
          key: "delete",
          label: "删除",
          artType: "delete",
          perm: "module_bailian:app:delete",
          run: () => handleDeleteRow(row),
        },
      ].filter((a) => !a.perm || hasAuth(a.perm));
      return renderTableOperationCell(actions);
    },
  },
] as ColumnOption<BailianAppTable>[]);

const syncParameterRows = (parameters?: Record<string, unknown>) => {
  parameterRows.value = parseStoredParameters(parameters);
  if (!parameterRows.value.length) {
    parameterRows.value = [];
  }
};

const addParameterRow = () => {
  parameterRows.value.push({ key: "", type: "string", label: "", test_placeholder: "" });
};

const removeParameterRow = (index: number) => {
  parameterRows.value.splice(index, 1);
};

const fillFormFromDetail = (row: BailianAppTable) => {
  editId.value = row.id;
  const params = row.default_parameters || {};
  bizParamsEnabled.value = parseBizParamsEnabled(params);
  formData.value = {
    name: row.name,
    app_id: row.app_id,
    api_key: "",
    icon: row.icon,
    default_parameters: params,
    retry_times: row.retry_times ?? 2,
    request_timeout: row.request_timeout ?? 120,
    stream_enabled: row.stream_enabled ?? true,
    status: row.status || "0",
    description: row.description,
  };
  syncParameterRows(params);
};

const openDialog = async (type: "add" | "edit", row?: BailianAppTable) => {
  dialogType.value = type;
  if (type === "add") {
    editId.value = undefined;
    formData.value = {
      name: "",
      app_id: "",
      api_key: "",
      icon: "",
      default_parameters: {},
      retry_times: 2,
      request_timeout: 120,
      stream_enabled: true,
      status: "0",
      description: "",
    };
    bizParamsEnabled.value = false;
    syncParameterRows();
    dialogVisible.value = true;
    return;
  }
  if (!row?.id) return;
  dialogVisible.value = true;
  editFormLoading.value = true;
  try {
    const { data: res } = await BailianAppAPI.getAppDetail(row.id);
    fillFormFromDetail(res.data);
  } catch {
    fillFormFromDetail(row);
  } finally {
    editFormLoading.value = false;
  }
};

const openDetail = async (id: number) => {
  const { data: res } = await BailianAppAPI.getAppDetail(id);
  detailParamsRaw.value = (res.data?.default_parameters as Record<string, unknown>) || {};
  detailData.value = {
    ...res.data,
    default_parameters: formatParametersForDetail(res.data?.default_parameters) as any,
    stream_enabled: (res.data?.stream_enabled ? "启用" : "关闭") as any,
    status: res.data?.status === "0" ? "启用" : "停用",
  };
  detailVisible.value = true;
};

const copyAccessToken = async () => {
  const token = detailData.value.access_token;
  if (!token) {
    ElMessage.warning("暂无对外令牌，请刷新详情或重新生成");
    return;
  }
  try {
    await navigator.clipboard.writeText(token);
    ElMessage.success("已复制对外令牌");
  } catch {
    ElMessage.error("复制失败，请手动选中「对外令牌」字段复制");
  }
};

const copyTokenFromTable = async (token?: string) => {
  if (!token) {
    ElMessage.warning("该行为空");
    return;
  }
  try {
    await navigator.clipboard.writeText(token);
    ElMessage.success("已复制对外令牌");
  } catch {
    ElMessage.error("复制失败");
  }
};

const handleSubmit = async () => {
  await formRef.value?.validate();
  submitLoading.value = true;
  try {
    const body = { ...formData.value, default_parameters: buildParameterSchema() };
    if (dialogType.value === "edit" && !body.api_key) delete body.api_key;
    if (dialogType.value === "add") {
      await BailianAppAPI.createApp(body);
      ElMessage.success("创建成功");
    } else {
      await BailianAppAPI.updateApp(editId.value!, body);
      ElMessage.success("修改成功");
    }
    dialogVisible.value = false;
    refreshData();
  } catch (error: any) {
    ElMessage.error(error?.message || "提交失败");
  } finally {
    submitLoading.value = false;
  }
};

const handleDeleteRow = async (row: BailianAppTable) => {
  if (!row.id) return;
  await ElMessageBox.confirm(`确认删除智能体「${row.name}」？删除后列表与智能对话页将不再显示。`, "提示", {
    type: "warning",
  });
  batchDeleting.value = true;
  try {
    await BailianAppAPI.deleteApp([row.id]);
    ElMessage.success("删除成功");
    clearSelection();
    await refreshData();
  } catch (error: any) {
    const msg = error?.message || "删除失败";
    ElMessage.error(msg);
    if (/不存在|已删除/.test(msg)) {
      clearSelection();
      await refreshData();
    }
  } finally {
    batchDeleting.value = false;
  }
};

const handleBatchDelete = async () => {
  if (!selectedIds.value.length) {
    ElMessage.warning("请先勾选要删除的智能体，或点击行内「删除」");
    return;
  }
  await ElMessageBox.confirm(
    `确认删除选中的 ${selectedIds.value.length} 条应用配置？`,
    "提示",
    { type: "warning" }
  );
  batchDeleting.value = true;
  try {
    await BailianAppAPI.deleteApp(selectedIds.value);
    ElMessage.success("删除成功");
    clearSelection();
    await refreshData();
  } catch (error: any) {
    const msg = error?.message || "删除失败";
    ElMessage.error(msg);
    if (/不存在|已删除/.test(msg)) {
      clearSelection();
      await refreshData();
    }
  } finally {
    batchDeleting.value = false;
  }
};

onActivated(() => {
  refreshData();
});

const runBatchStatus = async (status: string) => {
  await BailianAppAPI.batchApp({ ids: selectedIds.value, status });
  ElMessage.success("状态修改成功");
  refreshData();
};

const handleTestConnection = async () => {
  if (!detailData.value.id) return;
  connectionTesting.value = true;
  try {
    const { data: res } = await BailianAppAPI.testConnection(detailData.value.id);
    const ms = res.data?.response_time_ms;
    ElMessage.success(`百炼连接正常${ms != null ? `（${ms}ms）` : ""}`);
  } catch (error: any) {
    ElMessage.error(error?.message || "连接失败，请检查 App ID、API Key 与网络");
  } finally {
    connectionTesting.value = false;
  }
};

const handleRegenerateToken = async () => {
  if (!detailData.value.id) return;
  await ElMessageBox.confirm("重新生成后旧令牌将失效，确认继续？", "提示", { type: "warning" });
  regenerating.value = true;
  try {
    const { data: res } = await BailianAppAPI.regenerateToken(detailData.value.id);
    detailData.value.access_token = res.data?.access_token;
    ElMessage.success("令牌已重新生成");
    refreshData();
  } finally {
    regenerating.value = false;
  }
};

</script>

<style scoped>
.bailian-app-tip {
  margin-bottom: 12px;
}

.bailian-app-tip-list {
  margin: 8px 0 0;
  padding-left: 20px;
  line-height: 1.7;
  font-size: 13px;
}

.open-api-tip {
  margin-top: 16px;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  font-size: 13px;
}

.open-api-title {
  font-weight: 600;
  margin-bottom: 8px;
}

.open-api-code {
  margin: 8px 0;
  padding: 10px;
  background: var(--el-bg-color);
  border-radius: 6px;
  font-size: 12px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-all;
}

.open-api-note {
  margin: 0;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.token-actions {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.parameter-editor {
  width: 100%;
}

.parameter-row {
  display: grid;
  grid-template-columns: 1fr 110px 1fr 48px;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
}

.parameter-row--schema {
  grid-template-columns: 1fr 1fr 1fr 100px 48px;
}

.parameter-type {
  width: 110px;
}

.parameter-tip {
  margin-top: 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.5;
}
</style>
