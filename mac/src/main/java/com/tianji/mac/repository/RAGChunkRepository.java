package com.tianji.mac.repository;

import com.tianji.mac.entity.RAGChunk;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface RAGChunkRepository extends JpaRepository<RAGChunk, String> {
    List<RAGChunk> findByDocumentIdOrderByChunkIndexAsc(String documentId);
    void deleteByDocumentId(String documentId);
}
