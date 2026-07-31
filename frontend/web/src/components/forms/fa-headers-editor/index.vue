<!-- 请求头编辑器 - Postman风格 -->
<template>
  <div class="headers-editor">
    <div class="headers-table">
      <div class="headers-row header-row">
        <div class="header-cell key-cell">键 (Key)</div>
        <div class="header-cell value-cell">值 (Value)</div>
        <div class="header-cell desc-cell">描述</div>
        <div class="header-cell action-cell"></div>
      </div>

      <div
        v-for="(item, index) in headers"
        :key="index"
        class="headers-row"
        :class="{ disabled: !item.enabled }"
      >
        <div class="header-cell key-cell">
          <ElCheckbox
            v-model="item.enabled"
            class="enable-checkbox"
            @change="handleRowChange"
          />
          <ElInput
            v-model="item.key"
            placeholder="请输入键名"
            size="small"
            @input="handleRowChange"
          />
        </div>
        <div class="header-cell value-cell">
          <ElInput
            v-model="item.value"
            placeholder="请输入值"
            size="small"
            @input="handleRowChange"
          />
        </div>
        <div class="header-cell desc-cell">
          <ElInput
            v-model="item.description"
            placeholder="描述（可选）"
            size="small"
            @input="handleRowChange"
          />
        </div>
        <div class="header-cell action-cell">
          <ElButton
            type="danger"
            link
            size="small"
            @click="removeRow(index)"
          >
            <ElIcon><Delete /></ElIcon>
          </ElButton>
        </div>
      </div>

      <div class="add-row">
        <ElButton type="primary" link size="small" @click="addRow">
          <ElIcon><Plus /></ElIcon>
          添加请求头
        </ElButton>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Delete, Plus } from "@element-plus/icons-vue";
import type { HeaderItem } from "@/api/module_relay/config";

const props = defineProps<{
  modelValue: HeaderItem[];
}>();

const emit = defineEmits<{
  "update:modelValue": [value: HeaderItem[]];
}>();

const headers = ref<HeaderItem[]>(props.modelValue || []);

function addRow() {
  headers.value.push({
    key: "",
    value: "",
    description: "",
    enabled: true,
  });
  emit("update:modelValue", headers.value);
}

function removeRow(index: number) {
  headers.value.splice(index, 1);
  emit("update:modelValue", headers.value);
}

function handleRowChange() {
  emit("update:modelValue", headers.value);
}

// 监听外部变化
watch(
  () => props.modelValue,
  (newVal) => {
    headers.value = newVal || [];
  },
  { deep: true }
);
</script>

<style scoped lang="scss">
.headers-editor {
  width: 100%;

  .headers-table {
    border: 1px solid #ebeef5;
    border-radius: 4px;
    overflow: hidden;
    background: #fff;

    .headers-row {
      display: flex;
      border-bottom: 1px solid #ebeef5;

      &:last-child {
        border-bottom: none;
      }

      &.header-row {
        background-color: #fafafa;
        font-weight: 500;
        color: #909399;
        font-size: 14px;

        .header-cell {
          padding: 12px;
          border-right: 1px solid #ebeef5;

          &:last-child {
            border-right: none;
          }
        }
      }

      &.disabled {
        opacity: 0.5;
      }

      .header-cell {
        padding: 8px 12px;
        display: flex;
        align-items: center;
        gap: 8px;
        border-right: 1px solid #ebeef5;
        min-height: 40px;

        &:last-child {
          border-right: none;
        }

        &.key-cell {
          flex: 1;
          min-width: 0;
        }

        &.value-cell {
          flex: 1.5;
          min-width: 0;
        }

        &.desc-cell {
          flex: 1;
          min-width: 0;
        }

        &.action-cell {
          width: 60px;
          justify-content: center;
          padding: 8px;
        }

        .enable-checkbox {
          flex-shrink: 0;
        }

        .el-input {
          flex: 1;
          min-width: 0;

          :deep(.el-input__wrapper) {
            box-shadow: none;
            padding: 0;
          }

          :deep(.el-input__inner) {
            height: 32px;
            line-height: 32px;
          }
        }
      }
    }

    .add-row {
      padding: 12px;
      background-color: #fafafa;
      border-top: 1px solid #ebeef5;

      .el-button {
        color: #409eff;
        font-weight: 500;

        &:hover {
          color: #66b1ff;
        }
      }
    }
  }
}
</style>
