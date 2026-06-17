package com.tianji.mac.entity;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "rag_chunks")
@Data
@NoArgsConstructor @AllArgsConstructor @Builder
public class RAGChunk {
    @Id private String id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "document_id")
    @ToString.Exclude
    private RAGDocument document;

    @Column(name = "document_id", insertable = false, updatable = false)
    private String documentId;

    private Integer chunkIndex;
    @Column(columnDefinition = "TEXT") private String content;
    @Column(columnDefinition = "TEXT") private String embedding;
}
