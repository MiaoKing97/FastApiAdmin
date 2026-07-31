import { request } from "@utils";

const API_PATH = "/relay/config";

const RelayConfigAPI = {
  /** 分页查询接口配置 */
  list(query: RelayConfigPageQuery) {
    return request<ApiResponse<PageResult<RelayConfigTable>>>({
      url: `${API_PATH}/list`,
      method: "get",
      params: query,
    });
  },

  /** 查询详情 */
  detail(id: number) {
    return request<ApiResponse<RelayConfigTable>>({
      url: `${API_PATH}/detail/${id}`,
      method: "get",
    });
  },

  /** 新增接口配置 */
  create(body: RelayConfigForm) {
    return request<ApiResponse>({
      url: `${API_PATH}/create`,
      method: "post",
      data: body,
    });
  },

  /** 更新接口配置 */
  update(id: number, body: RelayConfigForm) {
    return request<ApiResponse>({
      url: `${API_PATH}/update/${id}`,
      method: "put",
      data: body,
    });
  },

  /** 删除接口配置 */
  delete(body: number[]) {
    return request<ApiResponse>({
      url: `${API_PATH}/delete`,
      method: "delete",
      data: body,
    });
  },

  /** 切换启用状态 */
  toggleStatus(body: { id: number; status: number }) {
    return request<ApiResponse>({
      url: `${API_PATH}/toggle-status`,
      method: "put",
      data: body,
    });
  },

  /** 刷新访问令牌 */
  refreshToken(id: number) {
    return request<ApiResponse<{ access_token: string }>>({
      url: `${API_PATH}/refresh-token/${id}`,
      method: "post",
    });
  },

  /** 导出 */
  export(body: RelayConfigPageQuery) {
    return request<Blob>({
      url: `${API_PATH}/export`,
      method: "post",
      data: body,
      responseType: "blob",
    });
  },
};

export default RelayConfigAPI;

export interface RelayConfigPageQuery extends PageQuery {
  name?: string;
  target_url?: string;
  method?: string;
  status?: number;
  created_time?: string[];
}

export interface RelayConfigTable {
  id?: number;
  name?: string;
  code?: string;
  target_url?: string;
  relay_path?: string;
  headers?: string;
  request_body?: string;
  method?: string;
  status?: number;
  description?: string;
  timeout?: number;
  log_enabled?: number;
  token_enabled?: number;
  access_token?: string;
  created_time?: string;
  updated_time?: string;
  created_by?: CommonType;
  updated_by?: CommonType;
}

export interface RelayConfigForm {
  id?: number;
  name?: string;
  code?: string;
  target_url?: string;
  headers?: any[]; // [{key, value, description}]
  request_body?: string;
  method?: string;
  status?: number;
  description?: string;
  timeout?: number;
  log_enabled?: number;
  token_enabled?: number;
  access_token?: string;
}

export interface HeaderItem {
  key: string;
  value: string;
  description: string;
  enabled?: boolean;
}
