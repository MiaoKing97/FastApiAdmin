<!-- 接口配置管理：列表 + 新增/编辑弹窗 + 详情 -->
<template>
  <div class="fa-full-height">
    <FaSearchBar
      v-show="showSearchBar"
      ref="searchBarRef"
      v-model="searchForm"
      :items="searchItems"
      :is-expand="false"
      :show-expand="true"
      :show-reset="true"
      :show-search="true"
      :default-expanded="false"
      @search="handleSearchBarSearch"
      @reset="onResetSearch"
    />

    <ElCard
      shadow="hover"
      class="fa-table-card"
      :style="{ 'margin-top': showSearchBar ? '12px' : '0' }"
    >
      <FaTableHeader
        v-model:columns="columnChecks"
        v-model:showSearchBar="showSearchBar"
        :loading="loading"
        @refresh="refreshData"
      >
        <template #left>
          <FaTableHeaderLeft
            :remove-ids="selectedIds"
            :perm-create="['module_relay:config:create']"
            :perm-export="['module_relay:config:export']"
            :perm-delete="['module_relay:config:delete']"
            :delete-loading="batchDeleting"
            @add="handleOpenDialog('create')"
            @export="openExport"
            @delete="handleBatchDelete"
          />
        </template>
      </FaTableHeader>

      <FaTable
        ref="faTableRef"
        row-key="id"
        :loading="loading"
        :data="data"
        :columns="columns"
        :pagination="pagination"
        @selection-change="onTableSelectionChange"
        @pagination:size-change="handleSizeChange"
        @pagination:current-change="handleCurrentChange"
      />
    </ElCard>

    <!-- 新增/编辑/详情弹窗 -->
    <FaDialog
      v-model="dialogVisible.visible"
      :title="dialogVisible.title"
      width="680px"
      dialog-class="crud-embed-dialog"
      modal-class="crud-embed-dialog"
      :form-mode="dialogVisible.type"
      :confirm-loading="submitLoading"
      @cancel="handleCloseDialog"
      @confirm="dialogVisible.type === 'detail' ? handleCloseDialog() : handleSubmit()"
    >
      <template v-if="dialogVisible.type === 'detail'">
        <FaDescriptions
          :column="2"
          :data="detailFormData"
          :items="detailItems"
          max-height="70vh"
        >
          <template #status="{ row }">
            <ElTag :type="row?.status === 1 ? 'success' : 'danger'">
              {{ row?.status === 1 ? "启用" : "禁用" }}
            </ElTag>
          </template>
          <template #method="{ row }">
            <ElTag :type="getMethodType((row as RelayConfigTable)?.method)" size="small">
              {{ (row as RelayConfigTable)?.method || "ALL" }}
            </ElTag>
          </template>
          <template #log_enabled="{ row }">
            <ElTag :type="row?.log_enabled === 1 ? 'success' : 'info'" size="small">
              {{ row?.log_enabled === 1 ? "开启" : "关闭" }}
            </ElTag>
          </template>
          <template #token_enabled="{ row }">
            <ElTag :type="row?.token_enabled === 1 ? 'warning' : 'info'" size="small">
              {{ row?.token_enabled === 1 ? "已启用" : "未启用" }}
            </ElTag>
          </template>
          <template #access_token="{ row }">
            <div v-if="(row as RelayConfigTable)?.access_token">
              <div class="token-display">
                <ElInput
                  :model-value="(row as RelayConfigTable)?.access_token"
                  readonly
                  :type="showDetailToken ? 'text' : 'password'"
                  style="flex: 1;"
                >
                  <template #suffix>
                    <ElIcon
                      class="cursor-pointer"
                      @click="showDetailToken = !showDetailToken"
                    >
                      <View v-if="!showDetailToken" />
                      <Hide v-else />
                    </ElIcon>
                  </template>
                </ElInput>
                <ElButton
                  type="primary"
                  link
                  @click="copyDetailToken((row as RelayConfigTable)?.access_token)"
                >
                  <ElIcon><CopyDocument /></ElIcon>
                  复制
                </ElButton>
              </div>

              <!-- 令牌使用说明 -->
              <div v-if="(row as RelayConfigTable)?.token_enabled === 1" class="token-usage-detail">
                <div class="usage-title">
                  <ElIcon color="#409EFF"><Promotion /></ElIcon>
                  <span>令牌使用方式（任选一种）</span>
                </div>
                <div class="usage-examples">
                  <div class="usage-item">
                    <div class="usage-label">方式一：Authorization 请求头（推荐）</div>
                    <div class="usage-code">
                      <code>Authorization: Bearer {{ (row as RelayConfigTable)?.access_token }}</code>
                    </div>
                  </div>
                  <div class="usage-item">
                    <div class="usage-label">方式二：X-Access-Token 请求头</div>
                    <div class="usage-code">
                      <code>X-Access-Token: {{ (row as RelayConfigTable)?.access_token }}</code>
                    </div>
                  </div>
                  <div class="usage-item">
                    <div class="usage-label">方式三：URL 参数</div>
                    <div class="usage-code">
                      <code>?token={{ (row as RelayConfigTable)?.access_token }}</code>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <span v-else style="color: #909399;">无</span>
          </template>
          <template #relay_path="{ row }">
            <div style="display: flex; flex-direction: column; gap: 6px;">
              <div class="inline-flex items-center gap-1">
                <ElTag size="small" type="info">ID</ElTag>
                <code class="text-xs bg-gray-100 px-2 py-1 rounded flex-1">/api/v1/relay/{{ row?.id }}</code>
                <FaCopyButton :text="`/api/v1/relay/${row?.id}`" />
              </div>
              <div v-if="(row as RelayConfigTable)?.code" class="inline-flex items-center gap-1">
                <ElTag size="small" type="success">编码</ElTag>
                <code class="text-xs bg-gray-100 px-2 py-1 rounded flex-1">/api/v1/relay/{{ (row as RelayConfigTable)?.code }}</code>
                <FaCopyButton :text="`/api/v1/relay/${(row as RelayConfigTable)?.code}`" />
              </div>
              <div class="inline-flex items-center gap-1">
                <ElTag size="small" type="warning">名称</ElTag>
                <code class="text-xs bg-gray-100 px-2 py-1 rounded flex-1">/api/v1/relay/{{ row?.name }}</code>
                <FaCopyButton :text="`/api/v1/relay/${row?.name}`" />
              </div>
            </div>
          </template>
          <template #headers="{ row }">
            <div v-if="(row as RelayConfigTable)?.headers" style="max-height: 150px; overflow: auto;">
              <div
                v-for="(item, index) in parseHeaders((row as RelayConfigTable)?.headers)"
                :key="index"
                style="display: flex; gap: 8px; margin-bottom: 4px; font-size: 12px;"
              >
                <ElTag size="small" type="primary">{{ item.key }}</ElTag>
                <span style="color: #606266;">{{ item.value }}</span>
                <span v-if="item.description" style="color: #909399; font-size: 11px;">
                  ({{ item.description }})
                </span>
              </div>
            </div>
            <span v-else style="color: #909399;">无</span>
          </template>
          <template #timeout="{ row }">
            {{ row?.timeout ?? 30 }} 秒
          </template>
        </FaDescriptions>
      </template>
      <template v-else>
        <FaForm
          :key="formRenderKey"
          ref="dataFormRef"
          v-model="formData"
          :items="formItems"
          :rules="rules"
          label-suffix=":"
          :label-width="100"
          label-position="right"
          :span="24"
          :gutter="16"
          :show-reset="false"
          :show-submit="false"
          class="crud-dialog-art-form"
        >
          <!-- 请求头编辑器插槽 -->
          <template #headers>
            <FaHeadersEditor
              :model-value="headersList"
              @update:model-value="handleHeadersChange"
            />
          </template>
          <!-- 请求体插槽 -->
          <template #request_body>
            <ElInput
              v-model="formData.request_body"
              type="textarea"
              :rows="5"
              placeholder='请输入请求体，例如：\n{"key": "value"}'
              style="width: 100%"
            />
          </template>
          <!-- 访问令牌插槽 -->
          <template #access_token>
            <div class="token-section" v-if="formData.id">
              <div class="token-display">
                <ElInput
                  :model-value="formData.access_token"
                  readonly
                  :type="showToken ? 'text' : 'password'"
                  placeholder="令牌将在创建后生成"
                  style="flex: 1;"
                >
                  <template #suffix>
                    <ElIcon
                      class="cursor-pointer"
                      @click="showToken = !showToken"
                    >
                      <View v-if="!showToken" />
                      <Hide v-else />
                    </ElIcon>
                  </template>
                </ElInput>
                <ElButton
                  type="primary"
                  link
                  @click="copyToken"
                  :disabled="!formData.access_token"
                >
                  <ElIcon><CopyDocument /></ElIcon>
                  复制
                </ElButton>
                <ElButton
                  type="warning"
                  link
                  @click="refreshToken"
                  :loading="refreshingToken"
                >
                  <ElIcon><Refresh /></ElIcon>
                  刷新
                </ElButton>
              </div>

              <!-- 令牌使用说明 -->
              <div v-if="formData.token_enabled === 1 && formData.access_token" class="token-usage">
                <div class="usage-title">
                  <ElIcon color="#409EFF"><Promotion /></ElIcon>
                  <span>令牌使用方式（任选一种）</span>
                </div>
                <div class="usage-examples">
                  <div class="usage-item">
                    <div class="usage-label">方式一：Authorization 请求头（推荐）</div>
                    <div class="usage-code">
                      <code>Authorization: Bearer {{ formData.access_token }}</code>
                      <ElButton link type="primary" size="small" @click="copyUsage('auth')">
                        <ElIcon><CopyDocument /></ElIcon>
                      </ElButton>
                    </div>
                  </div>
                  <div class="usage-item">
                    <div class="usage-label">方式二：X-Access-Token 请求头</div>
                    <div class="usage-code">
                      <code>X-Access-Token: {{ formData.access_token }}</code>
                      <ElButton link type="primary" size="small" @click="copyUsage('header')">
                        <ElIcon><CopyDocument /></ElIcon>
                      </ElButton>
                    </div>
                  </div>
                  <div class="usage-item">
                    <div class="usage-label">方式三：URL 参数</div>
                    <div class="usage-code">
                      <code>?token={{ formData.access_token }}</code>
                      <ElButton link type="primary" size="small" @click="copyUsage('query')">
                        <ElIcon><CopyDocument /></ElIcon>
                      </ElButton>
                    </div>
                  </div>
                </div>
                <div class="usage-tip">
                  <ElIcon color="#E6A23C"><WarningFilled /></ElIcon>
                  <span>启用令牌验证后，调用接口必须携带上述任一方式的有效令牌，否则返回 401 错误</span>
                </div>
              </div>

              <div v-else-if="formData.token_enabled === 0" class="token-tip">
                <ElIcon color="#909399"><InfoFilled /></ElIcon>
                <span>当前未启用令牌验证，任何人都可以调用此接口。建议在正式环境启用令牌验证。</span>
              </div>
            </div>
            <div v-else class="token-tip">
              <ElIcon color="#909399"><InfoFilled /></ElIcon>
              <span>令牌将在接口创建后自动生成</span>
            </div>
          </template>
        </FaForm>
      </template>
    </FaDialog>

    <!-- 接口测试弹窗 -->
    <FaDialog
      v-model="testDialogVisible"
      title="接口测试"
      width="800px"
      form-mode="detail"
      @confirm="testDialogVisible = false"
    >
      <div v-if="currentTestRow" class="test-dialog-content">
        <!-- 调用方式 -->
        <div class="test-section">
          <div class="section-title">调用方式</div>
          <div class="call-methods">
            <div class="method-item">
              <span class="method-label">通过 ID：</span>
              <code>/api/v1/relay/{{ currentTestRow.id }}</code>
              <ElButton link type="primary" size="small" @click="copyTestUrl('id')">
                <ElIcon><CopyDocument /></ElIcon>
              </ElButton>
            </div>
            <div v-if="currentTestRow.code" class="method-item">
              <span class="method-label">通过编码：</span>
              <code>/api/v1/relay/{{ currentTestRow.code }}</code>
              <ElButton link type="primary" size="small" @click="copyTestUrl('code')">
                <ElIcon><CopyDocument /></ElIcon>
              </ElButton>
            </div>
            <div class="method-item">
              <span class="method-label">通过名称：</span>
              <code>/api/v1/relay/{{ currentTestRow.name }}</code>
              <ElButton link type="primary" size="small" @click="copyTestUrl('name')">
                <ElIcon><CopyDocument /></ElIcon>
              </ElButton>
            </div>
          </div>
        </div>

        <!-- 目标地址 -->
        <div class="test-section">
          <div class="section-title">目标地址</div>
          <div class="target-url">{{ currentTestRow.target_url }}</div>
        </div>

        <!-- 请求配置 -->
        <div class="test-section">
          <div class="section-title">请求配置</div>
          <div class="request-config">
            <div class="config-row">
              <span class="config-label">请求方法</span>
              <ElSelect v-model="testForm.method" size="small" style="width: 120px;">
                <ElOption label="GET" value="GET" />
                <ElOption label="POST" value="POST" />
                <ElOption label="PUT" value="PUT" />
                <ElOption label="DELETE" value="DELETE" />
              </ElSelect>
            </div>
            <div class="config-row">
              <span class="config-label">请求体 (JSON)</span>
              <ElInput
                v-model="testForm.body"
                type="textarea"
                :rows="3"
                placeholder='{"key": "value"}'
              />
            </div>
          </div>
        </div>

        <!-- 执行按钮 -->
        <div class="test-actions">
          <ElButton
            type="primary"
            :loading="testResult.loading"
            @click="executeTest"
          >
            <ElIcon><VideoPlay /></ElIcon>
            发送请求
          </ElButton>
        </div>

        <!-- 响应结果 -->
        <div v-if="testResult.status || testResult.response" class="test-section">
          <div class="section-title">
            响应结果
            <ElTag
              v-if="testResult.status"
              :type="testResult.status >= 200 && testResult.status < 300 ? 'success' : 'danger'"
              size="small"
            >
              {{ testResult.status }}
            </ElTag>
            <span v-if="testResult.time" class="response-time">{{ testResult.time }}ms</span>
          </div>
          <pre class="response-body">{{ testResult.response }}</pre>
        </div>
      </div>
    </FaDialog>

    <FaExportDialog
      v-model="exportVisible"
      :content-config="exportContentConfig"
      :query-params="exportQueryParams"
      :page-data="data"
      :selection-data="selectedRows"
    />
  </div>
</template>

<script setup lang="ts">
import { h, ref, computed, reactive } from "vue";
import { useTable } from "@/hooks/core/useTable";
import { useImportExport } from "@/hooks/core/useImportExport";
import { useCrudDialog } from "@/hooks/core/useCrudDialog";
import { useCrudForm } from "@/hooks/core/useCrudForm";
import { useTableSelection } from "@/hooks/core/useTableSelection";
import { confirmDelete, confirmBatchDelete } from "@/hooks/core/useConfirm";
import { cleanEmptyArrayParams, stripPaginationParams } from "@/utils/query";
import type { ColumnOption } from "@/types/component";
import RelayConfigAPI, {
  type RelayConfigPageQuery,
  type RelayConfigTable,
  type RelayConfigForm,
} from "@/api/module_relay/config";
import { useAuth } from "@/hooks/core/useAuth";
import {
  renderTableOperationCell,
  type TableOperationAction,
} from "@utils";
import type { IObject } from "@/components/modal/types";
import type { SearchFormItem } from "@/components/forms/fa-search-bar/index.vue";
import type { FormItem } from "@/components/forms/fa-form/index.vue";
import type { DescriptionsItem, TagType } from "@/components/others/fa-descriptions/index.vue";
import FaSearchBar from "@/components/forms/fa-search-bar/index.vue";
import FaForm from "@/components/forms/fa-form/index.vue";
import FaCopyButton from "@/components/others/fa-copy-button/index.vue";
import FaHeadersEditor from "@/components/forms/fa-headers-editor/index.vue";
import { ElTag, ElMessage, ElSwitch, ElInput, ElIcon, ElMessageBox } from "element-plus";
import { Plus, Delete, CopyDocument, VideoPlay, View, Hide, Refresh, WarningFilled, InfoFilled, Promotion } from "@element-plus/icons-vue";

function confirmAction(message: string): Promise<void> {
  return ElMessageBox.confirm(message, "提示", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning",
  }).then(() => {});
}
import type { HeaderItem } from "@/api/module_relay/config";

defineOptions({
  name: "RelayConfig",
  inheritAttrs: false,
});

const { hasAuth } = useAuth();

// ============ 搜索表单 ============
type SearchForm = {
  name?: string;
  target_url?: string;
  method?: string;
  status?: number;
  created_time?: string[];
};

const searchForm = ref<SearchForm>({
  name: undefined,
  target_url: undefined,
  method: undefined,
  status: undefined,
  created_time: undefined,
});

const showSearchBar = ref(true);
const searchBarRef = ref<InstanceType<typeof FaSearchBar> | null>(null);

const methodOptions = ref([
  { label: "GET", value: "GET" },
  { label: "POST", value: "POST" },
  { label: "PUT", value: "PUT" },
  { label: "DELETE", value: "DELETE" },
  { label: "ALL", value: "ALL" },
]);

const statusOptions = ref([
  { label: "启用", value: 1 },
  { label: "禁用", value: 0 },
]);

const searchItems = computed<SearchFormItem[]>(() => [
  {
    label: "接口名称",
    key: "name",
    type: "input",
    placeholder: "请输入接口名称",
    clearable: true,
    span: 6,
  },
  {
    label: "目标地址",
    key: "target_url",
    type: "input",
    placeholder: "请输入目标接口地址",
    clearable: true,
    span: 6,
  },
  {
    label: "请求方法",
    key: "method",
    type: "select",
    props: {
      placeholder: "请选择请求方法",
      options: methodOptions.value,
      clearable: true,
    },
    span: 6,
  },
  {
    label: "状态",
    key: "status",
    type: "select",
    props: {
      placeholder: "请选择状态",
      options: statusOptions.value,
      clearable: true,
    },
    span: 6,
  },
  {
    label: "创建时间",
    key: "created_time",
    type: "datetimerange",
    span: 6,
    props: {
      type: "datetimerange",
      rangeSeparator: "至",
      startPlaceholder: "开始日期",
      endPlaceholder: "结束日期",
      format: "YYYY-MM-DD HH:mm:ss",
      valueFormat: "YYYY-MM-DD HH:mm:ss",
      style: { width: "100%" },
    },
  },
]);

function handleSearchBarSearch(params: SearchForm) {
  replaceSearchParams({
    name: params.name,
    target_url: params.target_url,
    method: params.method,
    status:
      params.status !== undefined && params.status !== null ? Number(params.status) : undefined,
    created_time:
      Array.isArray(params.created_time) && params.created_time.length === 2
        ? params.created_time
        : undefined,
  } as Record<string, unknown>);
  getData();
}

function onResetSearch() {
  searchForm.value = {
    name: undefined,
    target_url: undefined,
    method: undefined,
    status: undefined,
    created_time: undefined,
  };
  void resetSearchParams();
}

// ============ 表格 ============
const faTableRef = ref<{ elTableRef?: { clearSelection: () => void } } | null>(null);
const { selectedRows, selectedIds, batchDeleting, onTableSelectionChange } =
  useTableSelection<RelayConfigTable>();

function getMethodType(method?: string): TagType {
  const map: Record<string, TagType> = {
    GET: "success",
    POST: "primary",
    PUT: "warning",
    DELETE: "danger",
    ALL: "info",
  };
  return map[method || "ALL"] || "info";
}

const {
  columns,
  columnChecks,
  data,
  loading,
  pagination,
  searchParams,
  getData,
  replaceSearchParams,
  resetSearchParams,
  handleSizeChange,
  handleCurrentChange,
  refreshData,
  refreshRemove,
} = useTable({
  core: {
    apiFn: RelayConfigAPI.list,
    apiParams: {
      page_no: 1,
      page_size: 10,
    },
    columnsFactory: (): ColumnOption<RelayConfigTable>[] => [
      { type: "selection", width: 48, fixed: "left" },
      { type: "globalIndex", width: 56, label: "序号" },
      { prop: "name", label: "接口名称", minWidth: 150, showOverflowTooltip: true },
      { prop: "code", label: "接口编码", minWidth: 120, showOverflowTooltip: true },
      {
        prop: "method",
        label: "请求方法",
        width: 100,
        formatter: (row: RelayConfigTable) =>
          h(
            ElTag,
            { type: getMethodType(row.method), size: "small" },
            () => row.method || "ALL"
          ),
      },
      { prop: "target_url", label: "目标地址", minWidth: 250, showOverflowTooltip: true },
      {
        prop: "status",
        label: "状态",
        width: 100,
        formatter: (row: RelayConfigTable) =>
          h(ElSwitch, {
            modelValue: row.status === 1,
            onChange: (val: string | number | boolean) => handleToggleStatus(row, val === true || val === "true" || val === 1),
          }),
      },
      {
        prop: "log_enabled",
        label: "日志",
        width: 80,
        formatter: (row: RelayConfigTable) =>
          h(
            ElTag,
            { type: row.log_enabled === 1 ? "success" : "info", size: "small" },
            () => (row.log_enabled === 1 ? "开" : "关")
          ),
      },
      { prop: "description", label: "描述", minWidth: 150, showOverflowTooltip: true },
      { prop: "created_time", label: "创建时间", width: 168, showOverflowTooltip: true },
      {
        prop: "operation",
        label: "操作",
        width: 180,
        fixed: "right",
        align: "right",
        formatter: (row: RelayConfigTable) => formatOperationCell(row),
      },
    ],
  },
});

// ============ 操作列 ============
function buildRowActions(row: RelayConfigTable): TableOperationAction[] {
  const all: TableOperationAction[] = [
    {
      key: "detail",
      label: "详情",
      artType: "view",
      perm: "module_relay:config:detail",
      run: () => void handleOpenDialog("detail", row.id),
    },
    {
      key: "test",
      label: "测试",
      artType: "add",
      iconColor: "var(--el-color-warning)",
      perm: "module_relay:config:detail",
      run: () => handleTest(row),
    },
    {
      key: "edit",
      label: "编辑",
      artType: "edit",
      perm: "module_relay:config:update",
      run: () => void handleOpenDialog("update", row.id),
    },
    {
      key: "delete",
      label: "删除",
      artType: "delete",
      perm: "module_relay:config:delete",
      run: () => {
        if (row.id != null) deleteRow(row.id);
      },
    },
  ];
  return all.filter((a) => a.perm != null && hasAuth(a.perm));
}

function formatOperationCell(row: RelayConfigTable) {
  return renderTableOperationCell(buildRowActions(row));
}

// ============ CRUD ============
const { dialogVisible } = useCrudDialog();
const detailFormData = ref<RelayConfigTable>({});

const detailItems: DescriptionsItem[] = [
  { label: "接口名称", prop: "name" },
  { label: "接口编码", prop: "code" },
  { label: "请求方法", prop: "method", slot: "method" },
  { label: "状态", prop: "status", slot: "status" },
  { label: "目标地址", prop: "target_url", span: 2 },
  { label: "中转地址", prop: "relay_path", slot: "relay_path", span: 2 },
  { label: "请求头", prop: "headers", slot: "headers", span: 2 },
  { label: "超时时间", prop: "timeout", slot: "timeout" },
  { label: "日志记录", prop: "log_enabled", slot: "log_enabled" },
  { label: "令牌验证", prop: "token_enabled", slot: "token_enabled" },
  { label: "访问令牌", prop: "access_token", slot: "access_token", span: 2 },
  { label: "描述", prop: "description", span: 2 },
  { label: "创建时间", prop: "created_time" },
  { label: "更新时间", prop: "updated_time" },
];

const initialFormData: RelayConfigForm = {
  id: undefined,
  name: "",
  code: undefined,
  target_url: "",
  headers: [],
  request_body: undefined,
  method: undefined,
  status: 1,
  timeout: 30,
  log_enabled: 1,
  token_enabled: 0,
  access_token: undefined,
  description: undefined,
};

const formData = ref<RelayConfigForm>({ ...initialFormData });
const headersList = ref<HeaderItem[]>([]);

function handleHeadersChange(value: HeaderItem[]) {
  headersList.value = value;
  // 只更新 headersList，提交时再转换
}

function parseHeaders(headers?: any): HeaderItem[] {
  if (!headers) return [];
  if (typeof headers === "string") {
    try {
      const parsed = JSON.parse(headers);
      if (Array.isArray(parsed)) return parsed;
      // 兼容旧格式 {key: value}
      return Object.entries(parsed).map(([key, value]) => ({
        key,
        value: String(value),
        description: "",
        enabled: true,
      }));
    } catch {
      return [];
    }
  }
  if (Array.isArray(headers)) return headers;
  return [];
}

const rules = reactive({
  name: [{ required: true, message: "请输入接口名称", trigger: "blur" }],
  target_url: [
    { required: true, message: "请输入目标地址", trigger: "blur" },
    { type: "url", message: "请输入正确的URL地址", trigger: "blur" },
  ],
});

const dataFormRef = ref<InstanceType<typeof FaForm> | null>(null);
const formRenderKey = ref(0);

const formItems = computed<FormItem[]>(() => [
  {
    label: "接口名称",
    key: "name",
    type: "input",
    span: 24,
    props: { placeholder: "请输入接口名称", maxlength: 100 },
  },
  {
    label: "接口编码",
    key: "code",
    type: "input",
    span: 24,
    props: { placeholder: "可选，唯一标识", maxlength: 50 },
  },
  {
    label: "目标地址",
    key: "target_url",
    type: "input",
    span: 24,
    props: { placeholder: "https://api.example.com/endpoint" },
  },
  {
    label: "请求头",
    key: "headers",
    type: "custom",
    span: 24,
  },
  {
    label: "请求体",
    key: "request_body",
    type: "custom",
    span: 24,
  },
  {
    label: "请求方法",
    key: "method",
    type: "select",
    span: 12,
    props: {
      placeholder: "留空为ALL",
      options: methodOptions.value,
      clearable: true,
    },
  },
  {
    label: "超时时间",
    key: "timeout",
    type: "number",
    span: 12,
    props: {
      placeholder: "秒",
      min: 1,
      max: 300,
      style: { width: "100%" },
    },
  },
  {
    label: "状态",
    key: "status",
    type: "select",
    span: 12,
    props: {
      placeholder: "请选择状态",
      options: statusOptions.value,
    },
  },
  {
    label: "记录日志",
    key: "log_enabled",
    type: "select",
    span: 12,
    props: {
      placeholder: "是否记录调用日志",
      options: [
        { label: "开启", value: 1 },
        { label: "关闭", value: 0 },
      ],
    },
  },
  {
    label: "令牌验证",
    key: "token_enabled",
    type: "select",
    span: 12,
    props: {
      placeholder: "是否启用令牌验证",
      options: [
        { label: "开启", value: 1 },
        { label: "关闭", value: 0 },
      ],
    },
  },
  {
    label: "访问令牌",
    key: "access_token",
    type: "custom",
    span: 24,
  },
  {
    label: "描述",
    key: "description",
    type: "input",
    span: 24,
    props: {
      type: "textarea",
      rows: 3,
      maxlength: 500,
      showWordLimit: true,
      placeholder: "请输入接口描述",
    },
  },
]);

// 令牌相关状态和函数
const showToken = ref(false);
const showDetailToken = ref(false);
const refreshingToken = ref(false);

function copyToken() {
  if (formData.value.access_token) {
    navigator.clipboard.writeText(formData.value.access_token);
    ElMessage.success("令牌已复制到剪贴板");
  }
}

function copyDetailToken(token?: string) {
  if (token) {
    navigator.clipboard.writeText(token);
    ElMessage.success("令牌已复制到剪贴板");
  }
}

function copyUsage(type: 'auth' | 'header' | 'query') {
  if (!formData.value.access_token) return;
  let text = '';
  if (type === 'auth') {
    text = `Authorization: Bearer ${formData.value.access_token}`;
  } else if (type === 'header') {
    text = `X-Access-Token: ${formData.value.access_token}`;
  } else {
    text = `?token=${formData.value.access_token}`;
  }
  navigator.clipboard.writeText(text);
  ElMessage.success("已复制到剪贴板");
}

async function refreshToken() {
  if (!formData.value.id) return;
  try {
    await confirmAction("刷新令牌后，旧令牌将立即失效。确定要刷新吗？");
    refreshingToken.value = true;
    const res = await RelayConfigAPI.refreshToken(formData.value.id);
    if (res.data.success && res.data.data) {
      formData.value.access_token = res.data.data.access_token;
      ElMessage.success("令牌已刷新");
    }
  } catch (error) {
    // 用户取消或请求失败
  } finally {
    refreshingToken.value = false;
  }
}

const { submitLoading, handleCloseDialog, handleOpenDialog: originalHandleOpenDialog, handleSubmit } =
  useCrudForm<RelayConfigForm>({
    formData,
    initialFormData,
    dialogVisible,
    dataFormRef,
    formRenderKey,
    detailApi: async (id: number) => {
      const res = await RelayConfigAPI.detail(id);
      return { data: { data: res.data.data as any } };
    },
    createApi: async (form: RelayConfigForm) => {
      // 提交时将 headers 数组转换为 JSON 字符串
      const submitData = {
        ...form,
        headers: JSON.stringify(headersList.value.filter(h => h.key.trim())),
      };
      return RelayConfigAPI.create(submitData as any);
    },
    updateApi: async (id: number, form: RelayConfigForm) => {
      // 提交时将 headers 数组转换为 JSON 字符串
      const submitData = {
        ...form,
        headers: JSON.stringify(headersList.value.filter(h => h.key.trim())),
      };
      return RelayConfigAPI.update(id, submitData as any);
    },
    titles: { create: "新增接口", update: "编辑接口", detail: "接口详情" },
    detailFormData: detailFormData as any,
    onCreateSuccess: async () => {
      await refreshData();
    },
    onUpdateSuccess: async () => {
      await refreshData();
    },
  });

// 重写 handleOpenDialog 以解析请求头
async function handleOpenDialog(type: "create" | "update" | "detail", id?: number) {
  await originalHandleOpenDialog(type, id);
  // 解析请求头数据
  if (type !== "create" && formData.value.headers) {
    headersList.value = parseHeaders(formData.value.headers);
  } else {
    headersList.value = [];
  }
}

// ============ 测试接口 ============
const testDialogVisible = ref(false);
const testForm = ref({
  method: "POST",
  body: "",
  headers: [] as HeaderItem[],
});
const testResult = ref({
  loading: false,
  response: "",
  status: 0,
  time: 0,
});
const currentTestRow = ref<RelayConfigTable | null>(null);

function handleTest(row: RelayConfigTable) {
  currentTestRow.value = row;
  testForm.value = {
    method: row.method === "ALL" ? "POST" : row.method || "POST",
    body: row.request_body || "",
    headers: parseHeaders(row.headers),
  };
  testResult.value = { loading: false, response: "", status: 0, time: 0 };
  testDialogVisible.value = true;
}

async function executeTest() {
  if (!currentTestRow.value) return;

  testResult.value.loading = true;
  testResult.value.response = "";
  testResult.value.status = 0;
  testResult.value.time = 0;

  const startTime = Date.now();
  const row = currentTestRow.value;
  const relayPath = `/api/v1/relay/${row.code || row.id}`;
  const testUrl = `${window.location.origin}${relayPath}`;

  try {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    testForm.value.headers
      .filter((h) => h.key && h.enabled !== false)
      .forEach((h) => {
        headers[h.key] = h.value;
      });

    const response = await fetch(testUrl, {
      method: testForm.value.method,
      headers,
      body: testForm.value.body || undefined,
    });

    const endTime = Date.now();
    const text = await response.text();

    testResult.value.status = response.status;
    testResult.value.time = endTime - startTime;
    try {
      testResult.value.response = JSON.stringify(JSON.parse(text), null, 2);
    } catch {
      testResult.value.response = text;
    }
  } catch (error: any) {
    testResult.value.status = 0;
    testResult.value.time = Date.now() - startTime;
    testResult.value.response = `请求失败: ${error.message}`;
  } finally {
    testResult.value.loading = false;
  }
}

function copyTestUrl(type: "id" | "code" | "name") {
  if (!currentTestRow.value) return;
  const row = currentTestRow.value;
  let path = "";
  if (type === "id") path = `/api/v1/relay/${row.id}`;
  else if (type === "code") path = `/api/v1/relay/${row.code || row.id}`;
  else path = `/api/v1/relay/${row.name}`;

  const url = `${window.location.origin}${path}`;
  navigator.clipboard.writeText(url);
  ElMessage.success("已复制到剪贴板");
}
async function deleteRow(id: number) {
  try {
    await confirmDelete();
    await RelayConfigAPI.delete([id]);
    ElMessage.success("删除成功");
    faTableRef.value?.elTableRef?.clearSelection();
    await refreshRemove();
  } catch {
    // 用户取消
  }
}

async function handleBatchDelete() {
  const ids = selectedIds.value;
  if (ids.length === 0) return;
  try {
    await confirmBatchDelete(ids.length);
    batchDeleting.value = true;
    await RelayConfigAPI.delete(ids);
    ElMessage.success("批量删除成功");
    faTableRef.value?.elTableRef?.clearSelection();
    await refreshRemove();
  } catch {
    // 用户取消
  } finally {
    batchDeleting.value = false;
  }
}

// ============ 切换状态 ============
async function handleToggleStatus(row: RelayConfigTable, val: boolean) {
  try {
    await RelayConfigAPI.toggleStatus({ id: row.id!, status: val ? 1 : 0 });
    ElMessage.success(val ? "已启用" : "已禁用");
    await getData();
  } catch {
    // 恢复状态
  }
}

// ============ 导出 ============
const exportQueryParams = computed(() => {
  const sp = stripPaginationParams(searchParams as Record<string, unknown>);
  return cleanEmptyArrayParams(sp) as unknown as RelayConfigPageQuery;
});

const crudCols = computed(() =>
  columns.value.map((c: ColumnOption<RelayConfigTable>) => {
    const t = (c as { type?: string }).type;
    return {
      prop: c.prop,
      label: c.label,
      type: t === "selection" ? ("selection" as const) : ("default" as const),
      show: true,
    };
  })
);

const exportContentConfig = computed(() => ({
  permPrefix: "module_relay:config",
  cols: crudCols.value,
  exportsBlobAction: async (params: IObject) => {
    const merged = cleanEmptyArrayParams({
      ...(exportQueryParams.value as unknown as Record<string, unknown>),
      ...params,
    } as Record<string, unknown>);
    const res = await RelayConfigAPI.export(merged as unknown as RelayConfigPageQuery);
    return res.data as Blob;
  },
}));

const { exportVisible, openExport } = useImportExport();
</script>

<style scoped lang="scss">
.test-dialog-content {
  .test-section {
    margin-bottom: 20px;

    .section-title {
      font-weight: 600;
      font-size: 14px;
      color: #303133;
      margin-bottom: 12px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
  }

  .call-methods {
    background: #f5f7fa;
    border-radius: 6px;
    padding: 12px;

    .method-item {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
      font-size: 13px;

      &:last-child {
        margin-bottom: 0;
      }

      .method-label {
        color: #909399;
        min-width: 70px;
      }

      code {
        flex: 1;
        background: #fff;
        padding: 4px 8px;
        border-radius: 4px;
        font-family: Monaco, monospace;
        font-size: 12px;
        color: #409eff;
      }
    }
  }

  .target-url {
    background: #f5f7fa;
    padding: 8px 12px;
    border-radius: 4px;
    font-size: 13px;
    color: #606266;
    word-break: break-all;
  }

  .request-config {
    .config-row {
      margin-bottom: 12px;

      .config-label {
        display: block;
        font-size: 13px;
        color: #606266;
        margin-bottom: 6px;
      }
    }
  }

  .test-actions {
    margin: 16px 0;
    display: flex;
    justify-content: center;
  }

  .response-body {
    background: #1e1e1e;
    color: #d4d4d4;
    padding: 12px;
    border-radius: 6px;
    font-family: Monaco, monospace;
    font-size: 12px;
    max-height: 300px;
    overflow: auto;
    margin: 0;
    white-space: pre-wrap;
    word-break: break-all;
  }

  .response-time {
    font-size: 12px;
    color: #909399;
    font-weight: normal;
  }
}

.token-section {
  width: 100%;

  .token-display {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .token-usage,
  .token-usage-detail {
    margin-top: 16px;
    padding: 16px;
    background: linear-gradient(135deg, #f5f7fa 0%, #e8eaed 100%);
    border-radius: 8px;
    border: 1px solid #dcdfe6;

    .usage-title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 600;
      font-size: 14px;
      color: #303133;
      margin-bottom: 12px;
    }

    .usage-examples {
      display: flex;
      flex-direction: column;
      gap: 10px;

      .usage-item {
        .usage-label {
          font-size: 12px;
          color: #606266;
          margin-bottom: 4px;
          font-weight: 500;
        }

        .usage-code {
          background: #fff;
          padding: 8px 12px;
          border-radius: 4px;
          border: 1px solid #ebeef5;

          code {
            display: block;
            font-family: Monaco, Consolas, monospace;
            font-size: 12px;
            color: #409eff;
            word-break: break-all;
          }
        }
      }
    }
  }

  .token-usage {
    .usage-tip {
      display: flex;
      align-items: center;
      gap: 6px;
      margin-top: 12px;
      padding: 8px 12px;
      background: #fef0f0;
      border-radius: 4px;
      font-size: 12px;
      color: #f56c6c;

      span {
        flex: 1;
      }
    }
  }

  .token-tip {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 8px;
    padding: 8px 12px;
    background: #f5f7fa;
    border-radius: 4px;
    font-size: 12px;
    color: #909399;

    span {
      flex: 1;
    }
  }
}
</style>
