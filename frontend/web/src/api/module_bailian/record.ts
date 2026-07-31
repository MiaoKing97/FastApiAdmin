import { request } from "@utils";

const API_PATH = "/bailian/record";

const BailianRecordAPI = {
  getRecordList(query: BailianRecordPageQuery) {
    return request<ApiResponse<PageResult<BailianRecordTable>>>({
      url: `${API_PATH}/list`,
      method: "get",
      params: query,
    });
  },

  getRecordDetail(id: number) {
    return request<ApiResponse<BailianRecordTable>>({
      url: `${API_PATH}/detail/${id}`,
      method: "get",
    });
  },

  deleteRecord(body: number[]) {
    return request<ApiResponse>({
      url: `${API_PATH}/delete`,
      method: "delete",
      data: body,
    });
  },

  getStatistics(days = 30) {
    return request<ApiResponse<BailianStatistics>>({
      url: `${API_PATH}/statistics`,
      method: "get",
      params: { days },
    });
  },
};

export default BailianRecordAPI;

export interface BailianRecordPageQuery extends PageQuery {
  agent_name?: string;
  app_config_id?: number;
  source?: string;
  call_status?: string;
  question?: string;
  created_time?: string[];
}

export interface BailianRecordTable extends BaseType {
  app_config_id?: number;
  agent_name?: string;
  question?: string;
  answer?: string;
  session_id?: string;
  bailian_session_id?: string;
  source?: string;
  caller?: string;
  response_time_ms?: number;
  call_status?: string;
  error_message?: string;
}

export interface BailianStatistics {
  total: number;
  recent_total: number;
  success_total: number;
  failed_total: number;
  success_rate: number;
  avg_response_time_ms: number;
  days: number;
  by_agent: Array<{ agent_name: string; app_config_id: number; count: number }>;
  by_date: Array<{ date: string; count: number }>;
  by_source: Array<{ source: string; count: number }>;
  by_status: Array<{ call_status: string; count: number }>;
}
