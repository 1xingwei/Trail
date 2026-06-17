package com.tianji.mac.tool;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.*;

@Component
public class WebSearchTool implements AgentTool {
    private final ObjectMapper mapper = new ObjectMapper();
    private final HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();

    @Override public String name() { return "web_search"; }
    @Override public String description() { return "搜索互联网获取实时信息"; }
    @Override public Map<String, Object> parameters() {
        return Map.of("type", "object",
            "properties", Map.of("query", Map.of("type", "string", "description", "搜索关键词")),
            "required", List.of("query"));
    }

    @Override public String execute(Map<String, Object> params) {
        String q = (String) params.getOrDefault("query", "");
        if (q.isEmpty()) return "错误: 搜索关键词为空";
        try {
            String url = "https://api.duckduckgo.com/?q=" + URLEncoder.encode(q, StandardCharsets.UTF_8) + "&format=json&no_html=1";
            var req = HttpRequest.newBuilder().uri(URI.create(url)).timeout(Duration.ofSeconds(10)).GET().build();
            var resp = client.send(req, HttpResponse.BodyHandlers.ofString());
            var data = mapper.readTree(resp.body());
            var sb = new StringBuilder("搜索: " + q + "\n");
            if (!data.path("Heading").asText("").isEmpty()) sb.append("主题: ").append(data.path("Heading").asText()).append("\n");
            if (!data.path("Answer").asText("").isEmpty()) sb.append("答案: ").append(data.path("Answer").asText()).append("\n");
            if (!data.path("AbstractText").asText("").isEmpty()) sb.append("摘要: ").append(data.path("AbstractText").asText()).append("\n");
            if (!data.path("AbstractURL").asText("").isEmpty()) sb.append("来源: ").append(data.path("AbstractURL").asText()).append("\n");
            return sb.toString();
        } catch (Exception e) { return "搜索失败: " + e.getMessage(); }
    }
}
