package com.tianji.mac.entity;

import com.fasterxml.jackson.annotation.JsonIgnore;
import jakarta.persistence.*;
import lombok.*;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "conversations")
@Data
@NoArgsConstructor @AllArgsConstructor @Builder
public class Conversation {
    @Id private String id;
    @Column(nullable = false) private String title;
    @Column(nullable = false) private Long createdAt;
    @Column(nullable = false) private Long updatedAt;

    @JsonIgnore
    @OneToMany(mappedBy = "conversation", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("timestamp ASC")
    @ToString.Exclude
    private List<Message> messages = new ArrayList<>();
}
