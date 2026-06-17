package com.tianji.mac.controller;

import com.tianji.mac.service.ToolService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.*;

@RestController
@RequestMapping("/api/tools")
@RequiredArgsConstructor
public class ToolController {
    private final ToolService service;

    @GetMapping
    public ResponseEntity<Map<String, Object>> list() {
        var tools = service.list().stream().map(t -> Map.of(
            "name", t.name(), "description", t.description(), "parameters", t.parameters()
        )).toList();
        return ResponseEntity.ok(Map.of("tools", tools));
    }

    @PostMapping("/{name}")
    public ResponseEntity<?> execute(@PathVariable String name, @RequestBody Map<String, Object> body) {
        @SuppressWarnings("unchecked")
        Map<String, Object> params = (Map<String, Object>) body.getOrDefault("params", Map.of());
        return service.get(name)
                .<ResponseEntity<?>>map(t -> ResponseEntity.ok(Map.of("result", t.execute(params))))
                .orElse(ResponseEntity.notFound().build());
    }
}
