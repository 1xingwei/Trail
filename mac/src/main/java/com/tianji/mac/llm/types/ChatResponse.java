package com.tianji.mac.llm.types;

import lombok.Data;
import java.util.List;

@Data
public class ChatResponse {
    private String id;
    private List<Choice> choices;

    @Data
    public static class Choice {
        private int index;
        private ResponseMessage message;
        private Delta delta;

        @Data
        public static class ResponseMessage {
            private String role;
            private String content;
            private List<ChatRequest.ToolCall> toolCalls;
        }

        @Data
        public static class Delta {
            private String role;
            private String content;
        }
    }
}
