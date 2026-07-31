import { request } from "@utils";

const API_PATH = "/relay/log";

const RelayLogAPI = {
  /** 分页查询调用日志 */
  list(query: RelayLogPageQuery) {
    return request<ApiResponse<PageResult<RelayLogTable>>>({
      url: `${API_PATH}/list`,
      method: "get",
      params: query,
    });
  },

  /** 查询详情 */
  detail(id: number) {
    return request<ApiResponse<RelayLogTable>>({
      url: `${API_PATH}/detail/${id}`,
      method: "get",
    });
  },

  /** 删除日志 */
  delete(body: number[]) {
    return request<ApiResponse>({
      url: `${API_PATH}/delete`,
      method: "delete",
      data: body,
    });
  },

  /** 导出 */
  export(body: RelayLogPageQuery) {
    return request<Blob>({
      url: `${API_PATH}/export`,
      method: "post",
      data: body,
      responseType: "blob",
    });
  },
};

export default RelayLogAPI;

export interface RelayLogPageQuery extends PageQuery {
  config_name?: string;
  request_method?: string;
  response_code?: number;
  caller_ip?: string;
  status?: string;
  created_time?: string[];
}

export interface RelayLogTable extends BaseType {
  config_id?: number;
  config_name?: string;
  relay_path?: string;
  target_url?: string;
  request_method?: string;
  request_headers?: string;
  request_query?: string;
  request_body?: string;
  caller_ip?: string;
  caller_ua?: string;
  response_code?: number;
  response_body?: string;
  response_time?: string;
  status?: string;
  error_message?: string;
  created_by?: CommonType;
  updated_by?: CommonType;
}
