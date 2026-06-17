package com.tianji.mac.rag;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.tianji.mac.entity.RAGChunk;
import com.tianji.mac.entity.RAGDocument;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

@Slf4j
@Component
public class VectorStore {
    private final Map<String, Entry> store = new ConcurrentHashMap<>();
    private final ObjectMapper mapper = new ObjectMapper();

    public record Entry(RAGChunk chunk, List<Float> embedding) {}
    public record SearchResult(RAGChunk chunk, RAGDocument document, double score) {}

    public void add(RAGChunk chunk, List<Float> emb) { store.put(chunk.getId(), new Entry(chunk, emb)); }

    public void add(RAGChunk chunk) {
        if (chunk.getEmbedding() != null && !chunk.getEmbedding().isEmpty()) {
            try {
                List<Double> raw = mapper.readValue(chunk.getEmbedding(), new TypeReference<>() {});
                List<Float> emb = new ArrayList<>();
                for (Double d : raw) emb.add(d.floatValue());
                store.put(chunk.getId(), new Entry(chunk, emb));
            } catch (Exception e) { log.warn("Parse embedding fail: {}", chunk.getId()); }
        }
    }

    public List<SearchResult> search(List<Float> qEmb, int topK, Map<String, RAGDocument> docMap) {
        record Sc(String id, double s) {}
        List<Sc> scores = new ArrayList<>();
        for (var e : store.entrySet()) {
            if (e.getValue().embedding() == null) continue;
            scores.add(new Sc(e.getKey(), cosine(qEmb, e.getValue().embedding())));
        }
        scores.sort((a, b) -> Double.compare(b.s(), a.s()));
        List<SearchResult> res = new ArrayList<>();
        for (int i = 0; i < Math.min(topK, scores.size()); i++) {
            var e = store.get(scores.get(i).id());
            if (e == null) continue;
            res.add(new SearchResult(e.chunk(), docMap.get(e.chunk().getDocumentId()), scores.get(i).s()));
        }
        return res;
    }

    private double cosine(List<Float> a, List<Float> b) {
        int n = Math.min(a.size(), b.size());
        double dot = 0, na = 0, nb = 0;
        for (int i = 0; i < n; i++) { dot += a.get(i) * b.get(i); na += a.get(i) * a.get(i); nb += b.get(i) * b.get(i); }
        return (na == 0 || nb == 0) ? 0 : dot / (Math.sqrt(na) * Math.sqrt(nb));
    }

    public int size() { return store.size(); }
    public void clear() { store.clear(); }
}
