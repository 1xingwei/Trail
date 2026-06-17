package com.tianji.mac.llm;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.tianji.mac.llm.types.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import java.util.function.Consumer;

@Slf4j
@Component
@RequiredArgsConstructor
public class OpenAIClient {

    private final RestClient restClient;
    private final ObjectMapper mapper = new ObjectMapper();

    @Value("${openai.model}") private String model;
    @Value("${openai.embedding-model}") private String embeddingModel;
    @Value("${openai.api-key}") private String apiKey;
    @Value("${openai.base-url}") private String baseUrl;

    public ChatResponse chat(List<ChatRequest.Message> messages, List<Map<String, Object>> tools) {
        var builder = ChatRequest.builder().model(model).messages(messages)
                .temperature(0.7).maxTokens(2048);
        if (tools != null && !tools.isEmpty()) {
            builder.tools(tools).toolChoice("auto");
        }
        return restClient.post().uri("/chat/completions").body(builder.build())
                .retrieve().body(ChatResponse.class);
    }

    public void chatStream(List<ChatRequest.Message> messages, Consumer<String> onChunk,
                           Runnable onDone, Consumer<Throwable> onError) {
        var req = ChatRequest.builder().model(model).messages(messages)
                .stream(true).temperature(0.7).maxTokens(2048).build();

        new Thread(() -> {
            try {
                String body = mapper.writeValueAsString(req);
                var httpReq = HttpRequest.newBuilder()
                        .uri(java.net.URI.create(baseUrl + "/chat/completions"))
                        .header("Authorization", "Bearer " + apiKey)
                        .header("Content-Type", "application/json")
                        .header("Accept", "text/event-stream")
                        .timeout(Duration.ofSeconds(120))
                        .POST(HttpRequest.BodyPublishers.ofString(body))
                        .build();

                var client = HttpClient.newHttpClient();
                var resp = client.send(httpReq, HttpResponse.BodyHandlers.ofInputStream());
                if (resp.statusCode() != 200) { onError.accept(new RuntimeException("HTTP " + resp.statusCode())); return; }

                try (var r = new BufferedReader(new InputStreamReader(resp.body()))) {
                    String line;
                    while ((line = r.readLine()) != null) {
                        line = line.trim();
                        if (!line.startsWith("data: ")) continue;
                        String data = line.substring(6);
                        if ("[DONE]".equals(data)) { onDone.run(); return; }
                        try {
                            ChatResponse chunk = mapper.readValue(data, ChatResponse.class);
                            if (chunk.getChoices() != null) for (var c : chunk.getChoices())
                                if (c.getDelta() != null && c.getDelta().getContent() != null)
                                    onChunk.accept(c.getDelta().getContent());
                        } catch (Exception ignored) {}
                    }
                }
                onDone.run();
            } catch (Exception e) { log.error("Stream error: {}", e.getMessage()); onError.accept(e); }
        }).start();
    }

    public List<Float> createEmbedding(String text) {
        var resp = restClient.post().uri("/embeddings")
                .body(Map.of("model", embeddingModel, "input", text))
                .retrieve().body(EmbeddingResponse.class);
        if (resp != null && resp.getData() != null && !resp.getData().isEmpty())
            return resp.getData().get(0).getEmbedding();
        return List.of();
    }

    public List<List<Float>> createEmbeddings(List<String> texts) {
        return texts.stream().map(this::createEmbedding).toList();
    }
}
