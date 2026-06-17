package com.tianji.mac.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.tianji.mac.entity.Message;
import com.tianji.mac.event.AgentEvent;
import com.tianji.mac.llm.OpenAIClient;
import com.tianji.mac.llm.types.ChatRequest;
import com.tianji.mac.llm.types.ChatResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.*;
import java.util.concurrent.*;

@Slf4j
@Service
@RequiredArgsConstructor
public class AgentService {

    private final OpenAIClient llm;
    private final ToolService toolService;
    private final RAGService ragService;
    private final ObjectMapper mapper = new ObjectMapper();

    private static final String SYSTEM_PROMPT = """
            你是一个智能 AI 助手，具备以下能力:
            1. 对话交流 - 回答用户的各种问题
            2. 工具调用 - 使用工具完成复杂任务
            3. 知识库检索 - 搜索已上传的文档

            回复指南:
            - 使用中文回复用户
            - 当需要使用工具时，使用 function calling
            - 如果使用搜索结果，请注明信息来源
            - 保持友好、专业的语气
            """;

    /**
     * Run the agent loop and stream events via SseEmitter
     */
    public SseEmitter run(String userContent, List<Message> history) {
        SseEmitter emitter = new SseEmitter(300_000L); // 5 min timeout

        Executors.newSingleThreadExecutor().execute(() -> {
            try {
                // 1. RAG search
                String ragResult = null;
                try { ragResult = ragService.searchFormatted(userContent, 5); } catch (Exception ignored) {}

                // 2. Build messages
                List<ChatRequest.Message> messages = new ArrayList<>();
                messages.add(ChatRequest.Message.system(SYSTEM_PROMPT));

                if (ragResult != null && !ragResult.isEmpty() && !ragResult.contains("未找到")) {
                    messages.add(ChatRequest.Message.system("知识库相关内容:\n" + ragResult));
                }

                // History (last 20)
                int start = Math.max(0, history.size() - 20);
                for (int i = start; i < history.size(); i++) {
                    Message h = history.get(i);
                    messages.add(ChatRequest.Message.of(h.getRole(), h.getContent()));
                }
                messages.add(ChatRequest.Message.user(userContent));

                // 3. First LLM call with tools
                sendEvent(emitter, AgentEvent.builder().type("thinking").content("正在分析问题...").build());

                var toolDefs = toolService.toolDefs();
                ChatResponse resp = llm.chat(messages, toolDefs);
                ChatRequest.Message assistantMsg = convertResponse(resp);

                // 4. Check for tool calls
                if (assistantMsg.getToolCalls() != null && !assistantMsg.getToolCalls().isEmpty()) {
                    messages.add(assistantMsg);

                    for (var tc : assistantMsg.getToolCalls()) {
                        String toolName = tc.getFunction().getName();
                        String args = tc.getFunction().getArguments();
                        sendEvent(emitter, AgentEvent.builder().type("tool_call").tool(toolName).content("调用工具: " + toolName).build());

                        Map<String, Object> params = parseArgs(args);
                        var tool = toolService.get(toolName);
                        if (tool.isPresent()) {
                            try {
                                String result = tool.get().execute(params);
                                sendEvent(emitter, AgentEvent.builder().type("tool_call").tool(toolName).result(result).build());
                                messages.add(ChatRequest.Message.tool(tc.getId(), toolName, result));
                            } catch (Exception ex) {
                                messages.add(ChatRequest.Message.tool(tc.getId(), toolName, "Error: " + ex.getMessage()));
                            }
                        } else {
                            messages.add(ChatRequest.Message.tool(tc.getId(), toolName, "Tool not found: " + toolName));
                        }
                    }

                    sendEvent(emitter, AgentEvent.builder().type("thinking").content("正在综合结果...").build());
                }

                // 5. Stream final response
                StringBuilder full = new StringBuilder();
                llm.chatStream(messages,
                        chunk -> {
                            full.append(chunk);
                            try { sendEvent(emitter, AgentEvent.builder().type("text").content(chunk).build()); }
                            catch (Exception ignored) {}
                        },
                        () -> {
                            sendEvent(emitter, AgentEvent.builder().type("done").build());
                            emitter.complete();
                        },
                        err -> {
                            // Fallback: if streaming fails, use non-streaming
                            try {
                                ChatResponse fallback = llm.chat(messages, null);
                                String content = fallback.getChoices().get(0).getMessage().getContent();
                                sendEvent(emitter, AgentEvent.builder().type("text").content(content).build());
                            } catch (Exception e) {
                                sendEvent(emitter, AgentEvent.builder().type("error").error(e.getMessage()).build());
                            }
                            sendEvent(emitter, AgentEvent.builder().type("done").build());
                            emitter.complete();
                        }
                );

            } catch (Exception e) {
                log.error("Agent error: {}", e.getMessage());
                sendEvent(emitter, AgentEvent.builder().type("error").error(e.getMessage()).build());
                sendEvent(emitter, AgentEvent.builder().type("done").build());
                emitter.complete();
            }
        });

        return emitter;
    }

    private ChatRequest.Message convertResponse(ChatResponse resp) {
        if (resp.getChoices() == null || resp.getChoices().isEmpty()) {
            return ChatRequest.Message.assistant("");
        }
        var msg = resp.getChoices().get(0).getMessage();
        return ChatRequest.Message.builder()
                .role(msg.getRole() != null ? msg.getRole() : "assistant")
                .content(msg.getContent())
                .toolCalls(msg.getToolCalls())
                .build();
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> parseArgs(String args) {
        try {
            return mapper.readValue(args, Map.class);
        } catch (Exception e) {
            return Map.of();
        }
    }

    private void sendEvent(SseEmitter emitter, AgentEvent event) {
        try {
            emitter.send(SseEmitter.event().data(mapper.writeValueAsString(event)));
        } catch (IOException e) {
            log.warn("SSE send failed: {}", e.getMessage());
        }
    }
}
