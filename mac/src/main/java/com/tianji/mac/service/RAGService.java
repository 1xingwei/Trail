package com.tianji.mac.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.tianji.mac.entity.*;
import com.tianji.mac.llm.OpenAIClient;
import com.tianji.mac.rag.*;
import com.tianji.mac.repository.*;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;
import java.util.*;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class RAGService {
    private final RAGDocumentRepository docRepo;
    private final RAGChunkRepository chunkRepo;
    private final OpenAIClient llm;
    private final VectorStore vs;
    private final Chunker chunker;
    private final ObjectMapper mapper = new ObjectMapper();

    @PostConstruct
    public void init() {
        for (RAGChunk c : chunkRepo.findAll()) vs.add(c);
        log.info("VectorStore loaded: {} chunks", vs.size());
    }

    @Transactional
    public RAGDocument ingest(MultipartFile file) {
        try {
            String content = new String(file.getBytes());
            String name = file.getOriginalFilename() != null ? file.getOriginalFilename() : "unknown";
            var chunks = chunker.chunk(content);
            var embs = llm.createEmbeddings(chunks.stream().map(Chunker.Chunk::content).toList());

            var doc = docRepo.save(RAGDocument.builder().id(uid()).filename(name)
                    .content(content).chunkCount(chunks.size()).createdAt(System.currentTimeMillis()).build());

            for (int i = 0; i < chunks.size(); i++) {
                var c = chunks.get(i);
                var chunk = chunkRepo.save(RAGChunk.builder().id(uid()).document(doc).documentId(doc.getId())
                        .chunkIndex(c.index()).content(c.content()).embedding(mapper.writeValueAsString(embs.get(i))).build());
                vs.add(chunk, embs.get(i));
            }
            log.info("Ingested '{}': {} chunks", name, chunks.size());
            return doc;
        } catch (Exception e) { throw new RuntimeException("Ingest failed: " + e.getMessage(), e); }
    }

    @Transactional
    public void delete(String id) { chunkRepo.deleteByDocumentId(id); docRepo.deleteById(id); vs.clear(); chunkRepo.findAll().forEach(vs::add); }

    public List<RAGDocument> list() { return docRepo.findAll(); }

    public String searchFormatted(String query, int topK) {
        var qv = llm.createEmbedding(query);
        if (qv.isEmpty()) return "嵌入失败";
        var dm = docRepo.findAll().stream().collect(Collectors.toMap(RAGDocument::getId, d -> d));
        var res = vs.search(qv, topK, dm);
        if (res.isEmpty()) return "未找到相关内容";
        var sb = new StringBuilder("知识库搜索结果:\n\n");
        for (int i = 0; i < res.size(); i++) {
            var r = res.get(i);
            sb.append("--- ").append(i + 1).append(" (相关度:").append(String.format("%.2f", r.score()))
              .append(", 文档:").append(r.document() != null ? r.document().getFilename() : "?").append(") ---\n")
              .append(r.chunk().getContent()).append("\n\n");
        }
        return sb.toString();
    }

    public String getContent(String id) { return docRepo.findById(id).map(d -> "文档: " + d.getFilename() + "\n\n" + d.getContent()).orElse("未找到"); }
    public String getFilename(String id) { return docRepo.findById(id).map(RAGDocument::getFilename).orElse("?"); }
    private String uid() { return UUID.randomUUID().toString().replace("-", "").substring(0, 16); }
}
