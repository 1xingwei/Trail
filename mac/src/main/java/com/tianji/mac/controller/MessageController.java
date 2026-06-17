package com.tianji.mac.controller;

import com.tianji.mac.entity.Conversation;
import com.tianji.mac.entity.Message;
import com.tianji.mac.service.AgentService;
import com.tianji.mac.service.ConversationService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import java.util.*;

@RestController
@RequestMapping("/api/conversations/{id}/messages")
@RequiredArgsConstructor
public class MessageController {
    private final ConversationService convService;
    private final AgentService agentService;

    @GetMapping
    public ResponseEntity<Map<String, Object>> list(@PathVariable String id) {
        List<Map<String, Object>> msgs = convService.getMessages(id).stream().map(m -> {
            Map<String, Object> map = new LinkedHashMap<>();
            map.put("id", m.getId());
            map.put("role", m.getRole());
            map.put("content", m.getContent());
            map.put("toolName", m.getToolName());
            map.put("toolResult", m.getToolResult());
            map.put("timestamp", m.getTimestamp());
            return map;
        }).toList();
        return ResponseEntity.ok(Map.of("messages", msgs));
    }

    @PostMapping
    public SseEmitter send(@PathVariable String id, @RequestBody Map<String, String> body) {
        String content = body.getOrDefault("content", "");
        if (content.isEmpty()) throw new RuntimeException("content is required");

        Conversation conv = convService.get(id);
        if (conv == null) throw new RuntimeException("Conversation not found");

        // Save user message
        convService.saveMessage(id, "user", content);

        // Update title from first user message
        if ("新对话".equals(conv.getTitle())) {
            List<Message> msgs = convService.getMessages(id);
            long userCount = msgs.stream().filter(m -> "user".equals(m.getRole())).count();
            if (userCount <= 1) {
                String title = content.length() > 30 ? content.substring(0, 30) + "..." : content;
                convService.updateTitle(id, title);
            }
        }

        // Get history and run agent
        List<Message> history = convService.getMessages(id);
        SseEmitter emitter = agentService.run(content, history);

        // After agent completes, save assistant message
        emitter.onCompletion(() -> {
            // The agent's text events contain the full response
            // We'll save it via a callback mechanism — for simplicity, store via onCompletion
        });

        return emitter;
    }
}
