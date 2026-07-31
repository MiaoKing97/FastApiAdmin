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

    <ElCard shadow="hover" class="fa-table-card" :style="{ 'margin-top': showSearchBar ? '12px' : '0' }">
      <FaTableHeader v-model:showSearchBar="showSearchBar" :loading="loading" @refresh="refreshData">
        <template #left>
          <FaTableHeaderLeft
            :remove-ids="selectedIds"
            :perm-delete="['module_bailian:record:delete']"
            :delete-loading="batchDeleting"
            @delete="handleBatchDelete"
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

    <FaDialog v-model="detailVisible" title="问答详情" width="720px" form-mode="detail" @confirm="detailVisible = false">
      <FaDescriptions :column="1" :data="detailData" :items="detailItems">
        <template #source="{ row }">
          <ElTag :type="row?.source === 'api' ? 'warning' : 'primary'">
            {{ row?.source === 'api' ? 'API' : '网页' }}
          </ElTag>
        </template>
        <template #call_status="{ row }">
          <ElTag :type="row?.call_status === 'success' ? 'success' : 'danger'">
            {{ row?.call_status === 'success' ? '成功' : '失败' }}
          </ElTag>
        </template>
      </FaDescriptions>
    </FaDialog>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "BailianRecord", inheritAttrs: false });

import { reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import BailianRecordAPI, { type BailianRecordTable } from "@/api/module_bailian/record";
import { useTable } from "@/hooks";
import { useTableSelection } from "@/hooks/core/useTableSelection";
import { cleanEmptyArrayParams } from "@/utils/query";

const showSearchBar = ref(true);
const searchForm = ref({
  agent_name: "",
  source: "",
  call_status: "",
  question: "",
});
const detailVisible = ref(false);
const batchDeleting = ref(false);
const detailData = ref<BailianRecordTable>({});

const searchItems = [
  { label: "智能体", key: "agent_name", type: "input" as const },
  { label: "问题关键词", key: "question", type: "input" as const },
  {
    label: "来源",
    key: "source",
    type: "select" as const,
    props: {
      options: [
        { label: "网页", value: "web" },
        { label: "API", value: "api" },
      ],
    },
  },
  {
    label: "状态",
    key: "call_status",
    type: "select" as const,
    props: {
      options: [
        { label: "成功", value: "success" },
        { label: "失败", value: "failed" },
      ],
    },
  },
];

const detailItems = [
  { label: "智能体", prop: "agent_name" },
  { label: "来源", prop: "source", slot: "source" },
  { label: "调用方", prop: "caller" },
  { label: "状态", prop: "call_status", slot: "call_status" },
  { label: "响应耗时", prop: "response_time_ms" },
  { label: "会话ID", prop: "session_id" },
  { label: "提问时间", prop: "created_time" },
  { label: "用户问题", prop: "question" },
  { label: "智能体回答", prop: "answer" },
  { label: "错误信息", prop: "error_message" },
];

const { selectedIds, onTableSelectionChange } = useTableSelection<BailianRecordTable>();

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
    apiFn: BailianRecordAPI.getRecordList,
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

type BailianRecordSearchForm = {
  agent_name?: string;
  question?: string;
  source?: string;
  call_status?: string;
  created_time?: string[];
};

function normalizeQuery(params: Record<string, unknown>): BailianRecordSearchForm {
  return cleanEmptyArrayParams({ ...params }, ["created_time"]) as BailianRecordSearchForm;
}

async function handleSearchBarSearch(params: BailianRecordSearchForm) {
  replaceSearchParams(normalizeQuery(params as Record<string, unknown>) as any);
  getData();
}

async function onResetSearch() {
  searchForm.value = { agent_name: "", source: "", call_status: "", question: "" };
  await resetSearchParams();
}

const formatSource = (row: BailianRecordTable) => (row.source === "api" ? "API" : "网页");
const formatStatus = (row: BailianRecordTable) => (row.call_status === "success" ? "成功" : "失败");
const formatResponseTime = (row: BailianRecordTable) =>
  row.response_time_ms != null ? `${row.response_time_ms} ms` : "-";

const openDetail = async (id: number) => {
  const { data: res } = await BailianRecordAPI.getRecordDetail(id);
  detailData.value = {
    ...res.data,
    response_time_ms: formatResponseTime(res.data || {}),
  };
  detailVisible.value = true;
};

const columns = reactive([
  { type: "selection", width: 50 },
  { label: "ID", prop: "id", width: 70 },
  { label: "智能体", prop: "agent_name", minWidth: 110 },
  {
    label: "问题",
    prop: "question",
    minWidth: 200,
    formatter: (row: BailianRecordTable) =>
      row.question && row.question.length > 50 ? `${row.question.slice(0, 50)}...` : row.question,
  },
  {
    label: "回答",
    prop: "answer",
    minWidth: 200,
    formatter: (row: BailianRecordTable) =>
      row.answer && row.answer.length > 50 ? `${row.answer.slice(0, 50)}...` : row.answer || "-",
  },
  { label: "来源", prop: "source", width: 80, formatter: formatSource },
  { label: "状态", prop: "call_status", width: 80, formatter: formatStatus },
  { label: "耗时", prop: "response_time_ms", width: 90, formatter: formatResponseTime },
  { label: "提问时间", prop: "created_time", minWidth: 160 },
  {
    label: "操作",
    prop: "operation",
    width: 90,
    fixed: "right",
    formatter: (row: BailianRecordTable) => [{ label: "详情", onClick: () => openDetail(row.id!) }],
  },
]);

const handleBatchDelete = async () => {
  await ElMessageBox.confirm("确认删除选中的问答记录？", "提示", { type: "warning" });
  batchDeleting.value = true;
  try {
    await BailianRecordAPI.deleteRecord(selectedIds.value);
    ElMessage.success("删除成功");
    refreshData();
  } finally {
    batchDeleting.value = false;
  }
};

// useTable 已自动首次拉取数据
</script>
