package com.tianji.mac.entity;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "rag_documents")
@Data
@NoArgsConstructor @AllArgsConstructor @Builder
public class RAGDocument {
    @Id private String id;
    @Column(nullable = false) private String filename;
    @Column(columnDefinition = "TEXT") private String content;
    private Integer chunkCount;
    private Long createdAt;
}
