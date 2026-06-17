package com.tianji.mac.controller;

import com.tianji.mac.service.RAGService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import java.util.Map;

@RestController
@RequestMapping("/api/rag")
@RequiredArgsConstructor
public class RAGController {
    private final RAGService service;

    @GetMapping("/documents")
    public ResponseEntity<Map<String, Object>> list() {
        return ResponseEntity.ok(Map.of("documents", service.list()));
    }

    @PostMapping("/documents")
    public ResponseEntity<Map<String, Object>> upload(@RequestParam("file") MultipartFile file) {
        return ResponseEntity.ok(Map.of("document", service.ingest(file)));
    }

    @DeleteMapping("/documents/{id}")
    public ResponseEntity<Void> delete(@PathVariable String id) {
        service.delete(id);
        return ResponseEntity.noContent().build();
    }

    @PostMapping("/search")
    public ResponseEntity<Map<String, Object>> search(@RequestBody Map<String, Object> body) {
        String query = (String) body.getOrDefault("query", "");
        int topK = body.containsKey("topK") ? ((Number) body.get("topK")).intValue() : 5;
        return ResponseEntity.ok(Map.of("results", service.searchFormatted(query, topK)));
    }
}
