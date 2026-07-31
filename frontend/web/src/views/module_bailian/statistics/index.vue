<template>
  <div class="bailian-statistics fa-full-height" v-loading="loading">
    <div class="stat-toolbar">
      <span class="toolbar-label">统计范围</span>
      <ElSelect v-model="days" style="width: 140px" @change="loadStatistics">
        <ElOption label="近 7 天" :value="7" />
        <ElOption label="近 30 天" :value="30" />
        <ElOption label="近 90 天" :value="90" />
      </ElSelect>
      <ElButton :loading="loading" @click="loadStatistics">刷新</ElButton>
    </div>

    <ElRow :gutter="16" class="stat-cards">
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats?.total ?? 0 }}</div>
          <div class="stat-label">累计调用次数</div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value primary">{{ stats?.recent_total ?? 0 }}</div>
          <div class="stat-label">近 {{ days }} 天调用</div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value success">{{ agentCount }}</div>
          <div class="stat-label">活跃智能体数</div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value success">{{ stats?.success_rate ?? 0 }}%</div>
          <div class="stat-label">近 {{ days }} 天成功率</div>
        </ElCard>
      </ElCol>
    </ElRow>

    <ElRow :gutter="16" class="stat-cards">
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value success">{{ stats?.success_total ?? 0 }}</div>
          <div class="stat-label">成功调用</div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value danger">{{ stats?.failed_total ?? 0 }}</div>
          <div class="stat-label">失败调用</div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value info">{{ stats?.avg_response_time_ms ?? 0 }}ms</div>
          <div class="stat-label">平均响应耗时</div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :sm="12" :lg="6">
        <ElCard shadow="hover" class="stat-card">
          <div class="stat-value warning">{{ webCount }} / {{ apiCount }}</div>
          <div class="stat-label">网页 / API 调用</div>
        </ElCard>
      </ElCol>
    </ElRow>

    <ElRow :gutter="16" class="chart-row">
      <ElCol :xs="24" :lg="14">
        <ElCard shadow="hover" class="chart-card">
          <template #header>
            <span>每日调用趋势</span>
          </template>
          <FaLineChart
            height="320px"
            :loading="loading"
            :data="dateChartData"
            :x-axis-data="dateLabels"
            :show-area-color="true"
            :show-legend="false"
          />
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :lg="10">
        <ElCard shadow="hover" class="chart-card">
          <template #header>
            <span>来源分布</span>
          </template>
          <FaBarChart
            height="320px"
            :loading="loading"
            :data="sourceChartData"
            :x-axis-data="sourceLabels"
            :show-legend="false"
          />
        </ElCard>
      </ElCol>
    </ElRow>

    <ElRow :gutter="16" class="chart-row">
      <ElCol :span="24">
        <ElCard shadow="hover" class="chart-card">
          <template #header>
            <span>各智能体调用统计</span>
          </template>
          <FaBarChart
            height="360px"
            :loading="loading"
            :data="agentChartData"
            :x-axis-data="agentLabels"
            :show-legend="false"
            bar-width="40%"
          />
        </ElCard>
      </ElCol>
    </ElRow>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "BailianStatistics", inheritAttrs: false });

import { computed, onMounted, ref } from "vue";
import BailianRecordAPI, { type BailianStatistics } from "@/api/module_bailian/record";

const loading = ref(false);
const days = ref(30);
const stats = ref<BailianStatistics | null>(null);

const agentCount = computed(() => stats.value?.by_agent?.length ?? 0);

const webCount = computed(
  () => stats.value?.by_source?.find((item) => item.source === "web")?.count ?? 0
);
const apiCount = computed(
  () => stats.value?.by_source?.find((item) => item.source === "api")?.count ?? 0
);

const dateLabels = computed(() => stats.value?.by_date?.map((item) => item.date) ?? []);
const dateChartData = computed(() => stats.value?.by_date?.map((item) => item.count) ?? []);

const sourceLabels = computed(() =>
  (stats.value?.by_source ?? []).map((item) => (item.source === "api" ? "API" : "网页"))
);
const sourceChartData = computed(() => (stats.value?.by_source ?? []).map((item) => item.count));

const agentLabels = computed(() => stats.value?.by_agent?.map((item) => item.agent_name) ?? []);
const agentChartData = computed(() => stats.value?.by_agent?.map((item) => item.count) ?? []);

const loadStatistics = async () => {
  loading.value = true;
  try {
    const { data } = await BailianRecordAPI.getStatistics(days.value);
    stats.value = data.data;
  } finally {
    loading.value = false;
  }
};

onMounted(loadStatistics);
</script>

<style scoped lang="scss">
.bailian-statistics {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stat-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;

  .toolbar-label {
    font-size: 14px;
    color: var(--el-text-color-secondary);
  }
}

.stat-cards {
  margin-bottom: 0;
}

.stat-card {
  text-align: center;
  margin-bottom: 16px;

  .stat-value {
    font-size: 28px;
    font-weight: 700;
    line-height: 1.2;
    color: var(--el-text-color-primary);

    &.primary {
      color: var(--el-color-primary);
    }

    &.success {
      color: var(--el-color-success);
    }

    &.warning {
      color: var(--el-color-warning);
      font-size: 22px;
    }

    &.danger {
      color: var(--el-color-danger);
    }

    &.info {
      color: var(--el-color-info);
      font-size: 22px;
    }
  }

  .stat-label {
    margin-top: 8px;
    font-size: 13px;
    color: var(--el-text-color-secondary);
  }
}

.chart-row {
  margin-bottom: 0;
}

.chart-card {
  margin-bottom: 16px;
}
</style>
