package com.tianji.mac.entity;

import com.fasterxml.jackson.annotation.JsonIgnore;
import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "messages")
@Data
@NoArgsConstructor @AllArgsConstructor @Builder
public class Message {
    @Id private String id;

    @JsonIgnore
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "conversation_id")
    @ToString.Exclude
    private Conversation conversation;

    @Column(name = "conversation_id", insertable = false, updatable = false)
    private String conversationId;

    @Column(nullable = false) private String role;
    @Column(columnDefinition = "TEXT") private String content;
    private String toolName;
    @Column(columnDefinition = "TEXT") private String toolResult;
    @Column(nullable = false) private Long timestamp;
}
