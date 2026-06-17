package com.tianji.mac.service;

import com.tianji.mac.tool.*;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import java.util.*;

@Slf4j
@Service
@RequiredArgsConstructor
public class ToolService {
    private final CalculatorTool calculatorTool;
    private final DateTimeTool dateTimeTool;
    private final WebSearchTool webSearchTool;
    private final RAGService ragService;
    private final Map<String, AgentTool> registry = new LinkedHashMap<>();

    @PostConstruct
    void init() {
        reg(calculatorTool); reg(dateTimeTool); reg(webSearchTool);
        reg(new RagTool()); reg(new FileTool());
        log.info("ToolService: {} tools", registry.size());
    }

    private void reg(AgentTool t) { registry.put(t.name(), t); }

    public Optional<AgentTool> get(String n) { return Optional.ofNullable(registry.get(n)); }
    public Collection<AgentTool> list() { return registry.values(); }

    public List<Map<String, Object>> toolDefs() {
        return registry.values().stream().map(t -> Map.of(
            "type", "function",
            "function", Map.of("name", t.name(), "description", t.description(), "parameters", t.parameters())
        )).toList();
    }

    class RagTool implements AgentTool {
        @Override public String name() { return "rag_search"; }
        @Override public String description() { return "在知识库文档中搜索相关内容"; }
        @Override public Map<String, Object> parameters() { return Map.of("type","object",
            "properties", Map.of("query", Map.of("type","string","description","搜索关键词")), "required", List.of("query")); }
        @Override public String execute(Map<String, Object> p) {
            String q = (String) p.getOrDefault("query", ""); return q.isEmpty() ? "错误" : ragService.searchFormatted(q, 5);
        }
    }

    class FileTool implements AgentTool {
        @Override public String name() { return "file_read"; }
        @Override public String description() { return "读取已上传文档内容"; }
        @Override public Map<String, Object> parameters() { return Map.of("type","object",
            "properties", Map.of("document_id", Map.of("type","string","description","文档ID")), "required", List.of("document_id")); }
        @Override public String execute(Map<String, Object> p) {
            String id = (String) p.getOrDefault("document_id", ""); return id.isEmpty() ? "错误" : ragService.getContent(id);
        }
    }
}
