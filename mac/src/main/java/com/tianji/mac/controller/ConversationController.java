package com.tianji.mac.controller;

import com.tianji.mac.dto.CreateConversationRequest;
import com.tianji.mac.entity.Conversation;
import com.tianji.mac.service.ConversationService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.*;

@RestController
@RequestMapping("/api/conversations")
@RequiredArgsConstructor
public class ConversationController {
    private final ConversationService service;

    @GetMapping
    public ResponseEntity<Map<String, Object>> list() {
        return ResponseEntity.ok(Map.of("conversations", service.list().stream().map(c -> Map.of(
            "id", c.getId(), "title", c.getTitle(),
            "createdAt", c.getCreatedAt(), "updatedAt", c.getUpdatedAt()
        )).toList()));
    }

    @PostMapping
    public ResponseEntity<Map<String, Object>> create(@RequestBody(required = false) CreateConversationRequest req) {
        Conversation c = service.create(req != null ? req.getTitle() : "新对话");
        return ResponseEntity.ok(Map.of("conversation", c));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable String id) {
        service.delete(id);
        return ResponseEntity.noContent().build();
    }
}
