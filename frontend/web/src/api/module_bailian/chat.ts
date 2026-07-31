import { request } from "@utils";

const API_PATH = "/bailian/chat";

const getBaseApi = () => import.meta.env.VITE_APP_BASE_API || "";

const BailianChatAPI = {
  ask(body: BailianChatRequest, timeout = 120000) {
    return request<ApiResponse<BailianChatResponse>>({
      url: `${API_PATH}/ask`,
      method: "post",
      data: body,
      timeout,
    });
  },
  streamUrl() {
    return `${getBaseApi()}${API_PATH}/stream`;
  },
};

export default BailianChatAPI;

export interface BailianChatRequest {
  app_config_id: number;
  question: string;
  session_id?: string;
  parameters?: Record<string, unknown>;
}

export interface BailianChatStreamEvent extends Partial<BailianChatResponse> {
  event: "start" | "delta" | "done" | "error";
  answer?: string;
  message?: string;
}

export interface BailianChatResponse {
  answer: string;
  session_id: string;
  bailian_session_id?: string;
  response_time_ms?: number;
  record_id?: number;
  agent_name: string;
}
