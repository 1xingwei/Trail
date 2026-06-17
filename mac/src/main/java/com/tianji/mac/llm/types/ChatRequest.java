package com.tianji.mac.llm.types;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;
import java.util.List;
import java.util.Map;

@Data @Builder
public class ChatRequest {
    private String model;
    private List<Message> messages;
    private Boolean stream;
    private Double temperature;
    private Integer maxTokens;
    private List<Map<String, Object>> tools;
    private String toolChoice;

    @Data @Builder
    @NoArgsConstructor @AllArgsConstructor
    public static class Message {
        private String role;
        private String content;
        private String name;
        private String toolCallId;
        private List<ToolCall> toolCalls;

        public Message(String role, String content) { this.role = role; this.content = content; }
        public static Message of(String role, String content) { return builder().role(role).content(content).build(); }
        public static Message system(String c) { return of("system", c); }
        public static Message user(String c) { return of("user", c); }
        public static Message assistant(String c) { return of("assistant", c); }
        public static Message tool(String id, String name, String c) {
            Message m = new Message();
            m.role = "tool";
            m.toolCallId = id;
            m.name = name;
            m.content = c;
            return m;
        }
    }

    @Data @Builder
    public static class ToolCall {
        private String id;
        private String type;
        private FunctionCall function;

        @Data @Builder
        public static class FunctionCall {
            private String name;
            private String arguments;
        }
    }
}
