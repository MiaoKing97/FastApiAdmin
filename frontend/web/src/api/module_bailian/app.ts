import { request } from "@utils";

const API_PATH = "/bailian/app";

const BailianAppAPI = {
  getAppList(query: BailianAppPageQuery) {
    return request<ApiResponse<PageResult<BailianAppTable>>>({
      url: `${API_PATH}/list`,
      method: "get",
      params: query,
    });
  },

  getAppDetail(id: number) {
    return request<ApiResponse<BailianAppTable>>({
      url: `${API_PATH}/detail/${id}`,
      method: "get",
    });
  },

  getAvailableApps() {
    return request<ApiResponse<BailianAppSimple[]>>({
      url: `${API_PATH}/available`,
      method: "get",
    });
  },

  createApp(body: BailianAppForm) {
    return request<ApiResponse>({
      url: `${API_PATH}/create`,
      method: "post",
      data: body,
    });
  },

  updateApp(id: number, body: BailianAppForm) {
    return request<ApiResponse>({
      url: `${API_PATH}/update/${id}`,
      method: "put",
      data: body,
    });
  },

  deleteApp(body: number[]) {
    return request<ApiResponse>({
      url: `${API_PATH}/delete`,
      method: "delete",
      data: body,
    });
  },

  batchApp(body: BatchType) {
    return request<ApiResponse>({
      url: `${API_PATH}/available/setting`,
      method: "patch",
      data: body,
    });
  },

  regenerateToken(id: number) {
    return request<ApiResponse<BailianAppTable>>({
      url: `${API_PATH}/regenerate-token/${id}`,
      method: "post",
    });
  },

  testConnection(id: number) {
    return request<ApiResponse<{ ok: boolean; response_time_ms?: number; answer_preview?: string }>>({
      url: `${API_PATH}/test-connection/${id}`,
      method: "post",
      timeout: 120000,
    });
  },
};

export default BailianAppAPI;

export interface BailianAppPageQuery extends PageQuery {
  name?: string;
  app_id?: string;
  status?: string;
  created_time?: string[];
}

export interface BailianAppTable extends BaseType {
  name?: string;
  app_id?: string;
  api_key?: string;
  access_token?: string;
  icon?: string;
  default_parameters?: Record<string, unknown>;
  retry_times?: number;
  request_timeout?: number;
  stream_enabled?: boolean;
  status?: string;
  description?: string;
}

export interface BailianBizField {
  key: string;
  type?: string;
  label?: string;
  /** 仅智能对话预填，不对外固定下发 */
  test_placeholder?: string;
}

export interface BailianAppSimple {
  id: number;
  name: string;
  icon?: string;
  description?: string;
  status?: string;
  biz_param_fields?: BailianBizField[];
}

export interface BailianAppForm extends BaseFormType {
  name?: string;
  app_id?: string;
  api_key?: string;
  icon?: string;
  default_parameters?: Record<string, unknown>;
  retry_times?: number;
  request_timeout?: number;
  stream_enabled?: boolean;
  status?: string;
  description?: string;
}
