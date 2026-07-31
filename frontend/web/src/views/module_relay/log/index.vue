<!-- 接口调用日志：查看中转接口的输入/输出日志 -->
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
            :perm-export="['module_relay:log:export']"
            :perm-delete="['module_relay:log:delete']"
            :delete-loading="batchDeleting"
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

    <!-- 日志详情弹窗 -->
    <FaDialog
      v-model="detailVisible"
      title="调用日志详情"
      width="1000px"
      form-mode="detail"
      @confirm="detailVisible = false"
    >
      <ElTabs v-model="activeTab" class="log-detail-tabs">
        <ElTabPane label="基本信息" name="basic">
          <FaDescriptions
            :column="2"
            :data="detailData"
            :items="basicInfoItems"
            label-width="120px"
          >
            <template #status="{ row }">
              <ElTag
                :type="
                  (row as RelayLogTable)?.status === 'success'
                    ? 'success'
                    : (row as RelayLogTable)?.status === 'failed'
                      ? 'danger'
                      : 'warning'
                "
              >
                {{ getStatusLabel((row as RelayLogTable)?.status) }}
              </ElTag>
            </template>
            <template #response_code="{ row }">
              <ElTag :type="getStatusCodeType((row as RelayLogTable)?.response_code)" size="small">
                {{ (row as RelayLogTable)?.response_code ?? "-" }}
              </ElTag>
            </template>
            <template #request_method="{ row }">
              <ElTag :type="getMethodType((row as RelayLogTable)?.request_method)" size="small">
                {{ (row as RelayLogTable)?.request_method }}
              </ElTag>
            </template>
            <template #response_time="{ row }">
              {{ (row as RelayLogTable)?.response_time ?? "-" }}
            </template>
          </FaDescriptions>
        </ElTabPane>

        <ElTabPane label="请求数据 (Input)" name="request">
          <div class="log-section">
            <div class="log-section-title">
              <ElIcon><Document /></ElIcon>
              请求头 (Headers)
            </div>
            <FaJsonPretty :value="detailData.request_headers || ''" height="150px" />
          </div>
          <div class="log-section">
            <div class="log-section-title">
              <ElIcon><QuestionFilled /></ElIcon>
              查询参数 (Query)
            </div>
            <FaJsonPretty :value="detailData.request_query || ''" height="100px" />
          </div>
          <div class="log-section">
            <div class="log-section-title">
              <ElIcon><DocumentChecked /></ElIcon>
              请求体 (Body)
            </div>
            <FaJsonPretty :value="detailData.request_body || ''" height="200px" />
          </div>
        </ElTabPane>

        <ElTabPane label="响应数据 (Output)" name="response">
          <div class="log-section">
            <div class="log-section-title">
              <ElIcon><DocumentCopy /></ElIcon>
              响应体 (Response)
            </div>
            <FaJsonPretty :value="detailData.response_body || ''" height="300px" />
          </div>
          <div v-if="detailData.error_message" class="log-section">
            <div class="log-section-title error">
              <ElIcon><WarningFilled /></ElIcon>
              错误信息
            </div>
            <ElAlert
              type="error"
              :title="detailData.error_message"
              show-icon
              :closable="false"
            />
          </div>
        </ElTabPane>
      </ElTabs>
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
import { h, ref, computed } from "vue";
import { useTable } from "@/hooks/core/useTable";
import { useImportExport } from "@/hooks/core/useImportExport";
import { useTableSelection } from "@/hooks/core/useTableSelection";
import { confirmDelete, confirmBatchDelete } from "@/hooks/core/useConfirm";
import { cleanEmptyArrayParams, stripPaginationParams } from "@/utils/query";
import type { ColumnOption } from "@/types/component";
import RelayLogAPI, {
  type RelayLogPageQuery,
  type RelayLogTable,
} from "@/api/module_relay/log";
import { useAuth } from "@/hooks/core/useAuth";
import {
  renderTableOperationCell,
  type TableOperationAction,
} from "@utils";
import type { IObject } from "@/components/modal/types";
import type { SearchFormItem } from "@/components/forms/fa-search-bar/index.vue";
import type { DescriptionsItem, TagType } from "@/components/others/fa-descriptions/index.vue";
import FaSearchBar from "@/components/forms/fa-search-bar/index.vue";
import {
  ElTag,
  ElMessage,
  ElTabs,
  ElTabPane,
  ElAlert,
  ElIcon,
} from "element-plus";
import {
  Document,
  QuestionFilled,
  DocumentChecked,
  DocumentCopy,
  WarningFilled,
} from "@element-plus/icons-vue";

defineOptions({
  name: "RelayLog",
  inheritAttrs: false,
});

const { hasAuth } = useAuth();

// ============ 搜索表单 ============
type SearchForm = {
  config_name?: string;
  request_method?: string;
  response_code?: string | number;
  caller_ip?: string;
  status?: string;
  created_time?: string[];
};

const searchForm = ref<SearchForm>({
  config_name: undefined,
  request_method: undefined,
  response_code: undefined,
  caller_ip: undefined,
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
]);

const statusOptions = ref([
  { label: "成功", value: "success" },
  { label: "失败", value: "failed" },
  { label: "超时", value: "timeout" },
]);

const searchItems = computed<SearchFormItem[]>(() => [
  {
    label: "接口名称",
    key: "config_name",
    type: "input",
    placeholder: "请输入接口名称",
    clearable: true,
    span: 6,
  },
  {
    label: "请求方法",
    key: "request_method",
    type: "select",
    props: {
      placeholder: "请选择请求方法",
      options: methodOptions.value,
      clearable: true,
    },
    span: 6,
  },
  {
    label: "响应状态码",
    key: "response_code",
    type: "input",
    placeholder: "如 200, 404, 500",
    clearable: true,
    span: 6,
  },
  {
    label: "调用IP",
    key: "caller_ip",
    type: "input",
    placeholder: "请输入调用方IP",
    clearable: true,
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
    label: "调用时间",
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
    config_name: params.config_name,
    request_method: params.request_method,
    response_code:
      params.response_code !== undefined &&
      params.response_code !== null &&
      params.response_code !== ""
        ? Number(params.response_code)
        : undefined,
    caller_ip: params.caller_ip,
    status: params.status,
    created_time:
      Array.isArray(params.created_time) && params.created_time.length === 2
        ? params.created_time
        : undefined,
  } as Record<string, unknown>);
  getData();
}

function onResetSearch() {
  searchForm.value = {
    config_name: undefined,
    request_method: undefined,
    response_code: undefined,
    caller_ip: undefined,
    status: undefined,
    created_time: undefined,
  };
  void resetSearchParams();
}

// ============ 表格 ============
const faTableRef = ref<{ elTableRef?: { clearSelection: () => void } } | null>(null);
const { selectedRows, selectedIds, batchDeleting, onTableSelectionChange } =
  useTableSelection<RelayLogTable>();

function getMethodType(method?: string): TagType {
  const map: Record<string, TagType> = {
    GET: "success",
    POST: "primary",
    PUT: "warning",
    DELETE: "danger",
  };
  return map[method || ""] || "info";
}

function getStatusCodeType(code?: number): TagType {
  if (!code) return "info";
  if (code >= 200 && code < 300) return "success";
  if (code >= 400 && code < 500) return "warning";
  if (code >= 500) return "danger";
  return "info";
}

function getStatusLabel(status?: string): string {
  const map: Record<string, string> = {
    success: "成功",
    failed: "失败",
    timeout: "超时",
  };
  return map[status || ""] || "未知";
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
    apiFn: RelayLogAPI.list,
    apiParams: {
      page_no: 1,
      page_size: 10,
    },
    columnsFactory: (): ColumnOption<RelayLogTable>[] => [
      { type: "selection", width: 48, fixed: "left" },
      { type: "globalIndex", width: 56, label: "序号" },
      { prop: "config_name", label: "接口名称", minWidth: 150, showOverflowTooltip: true },
      {
        prop: "request_method",
        label: "方法",
        width: 80,
        formatter: (row: RelayLogTable) =>
          h(
            ElTag,
            { type: getMethodType(row.request_method), size: "small" },
            () => row.request_method || ""
          ),
      },
      { prop: "caller_ip", label: "调用IP", minWidth: 130 },
      {
        prop: "response_code",
        label: "状态码",
        width: 90,
        formatter: (row: RelayLogTable) =>
          h(
            ElTag,
            { type: getStatusCodeType(row.response_code), size: "small" },
            () => String(row.response_code ?? "-")
          ),
      },
      {
        prop: "status",
        label: "状态",
        width: 80,
        formatter: (row: RelayLogTable) =>
          h(
            ElTag,
            {
              type:
                row.status === "success"
                  ? "success"
                  : row.status === "failed"
                    ? "danger"
                    : "warning",
              size: "small",
            },
            () => getStatusLabel(row.status)
          ),
      },
      { prop: "response_time", label: "耗时", width: 100 },
      { prop: "caller_ua", label: "User-Agent", minWidth: 200, showOverflowTooltip: true },
      { prop: "created_time", label: "调用时间", width: 168, showOverflowTooltip: true },
      {
        prop: "operation",
        label: "操作",
        width: 120,
        fixed: "right",
        align: "right",
        formatter: (row: RelayLogTable) => formatOperationCell(row),
      },
    ],
  },
});

// ============ 操作列 ============
function buildRowActions(row: RelayLogTable): TableOperationAction[] {
  const all: TableOperationAction[] = [
    {
      key: "detail",
      label: "详情",
      artType: "view",
      perm: "module_relay:log:detail",
      run: () => handleDetail(row),
    },
    {
      key: "delete",
      label: "删除",
      artType: "delete",
      perm: "module_relay:log:delete",
      run: () => {
        if (row.id != null) deleteRow(row.id);
      },
    },
  ];
  return all.filter((a) => a.perm != null && hasAuth(a.perm));
}

function formatOperationCell(row: RelayLogTable) {
  return renderTableOperationCell(buildRowActions(row));
}

// ============ 详情 ============
const detailVisible = ref(false);
const detailData = ref<RelayLogTable>({});
const activeTab = ref("basic");

const basicInfoItems: DescriptionsItem[] = [
  { label: "接口名称", prop: "config_name" },
  { label: "调用时间", prop: "created_time" },
  { label: "请求方法", prop: "request_method", slot: "request_method" },
  { label: "响应状态码", prop: "response_code", slot: "response_code" },
  { label: "中转路径", prop: "relay_path" },
  { label: "目标地址", prop: "target_url" },
  { label: "调用IP", prop: "caller_ip" },
  { label: "耗时", prop: "response_time", slot: "response_time" },
  { label: "状态", prop: "status", slot: "status" },
  { label: "User-Agent", prop: "caller_ua", span: 2 },
];

async function handleDetail(row: RelayLogTable) {
  try {
    const res = await RelayLogAPI.detail(row.id!);
    if (res.data.success) {
      detailData.value = res.data.data;
      activeTab.value = "basic";
      detailVisible.value = true;
    }
  } catch {
    // 请求失败
  }
}

// ============ 删除 ============
async function deleteRow(id: number) {
  try {
    await confirmDelete();
    await RelayLogAPI.delete([id]);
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
    await RelayLogAPI.delete(ids);
    ElMessage.success("批量删除成功");
    faTableRef.value?.elTableRef?.clearSelection();
    await refreshRemove();
  } catch {
    // 用户取消
  } finally {
    batchDeleting.value = false;
  }
}

// ============ 导出 ============
const exportQueryParams = computed(() => {
  const sp = stripPaginationParams(searchParams as Record<string, unknown>);
  return cleanEmptyArrayParams(sp) as unknown as RelayLogPageQuery;
});

const crudCols = computed(() =>
  columns.value.map((c: ColumnOption<RelayLogTable>) => {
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
  permPrefix: "module_relay:log",
  cols: crudCols.value,
  exportsBlobAction: async (params: IObject) => {
    const merged = cleanEmptyArrayParams({
      ...(exportQueryParams.value as unknown as Record<string, unknown>),
      ...params,
    } as Record<string, unknown>);
    const res = await RelayLogAPI.export(merged as unknown as RelayLogPageQuery);
    return res.data as Blob;
  },
}));

const { exportVisible, openExport } = useImportExport();
</script>

<style scoped lang="scss">
.log-detail-tabs {
  :deep(.el-tabs__content) {
    padding: 16px 0;
  }
}

.log-section {
  margin-bottom: 20px;

  &:last-child {
    margin-bottom: 0;
  }

  .log-section-title {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 8px;
    font-weight: 500;
    color: #606266;
    font-size: 14px;

    &.error {
      color: #f56c6c;
    }
  }
}
</style>
