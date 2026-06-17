package com.tianji.mac.service;

import com.tianji.mac.entity.*;
import com.tianji.mac.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;

@Service
@RequiredArgsConstructor
public class ConversationService {
    private final ConversationRepository convRepo;
    private final MessageRepository msgRepo;

    public List<Conversation> list() { return convRepo.findAllByOrderByUpdatedAtDesc(); }
    public Conversation get(String id) { return convRepo.findById(id).orElse(null); }

    @Transactional
    public Conversation create(String title) {
        return convRepo.save(Conversation.builder()
                .id(uid()).title(title != null && !title.isBlank() ? title : "新对话")
                .createdAt(System.currentTimeMillis()).updatedAt(System.currentTimeMillis()).build());
    }

    @Transactional
    public void delete(String id) { convRepo.deleteById(id); }

    @Transactional
    public Message saveMessage(String convId, String role, String content) {
        Conversation conv = convRepo.findById(convId).orElse(null);
        if (conv == null) throw new RuntimeException("Conversation not found: " + convId);

        Message m = Message.builder()
                .id(uid()).conversation(conv).role(role)
                .content(content).timestamp(System.currentTimeMillis()).build();
        m = msgRepo.save(m);
        conv.setUpdatedAt(System.currentTimeMillis());
        convRepo.save(conv);
        return m;
    }

    @Transactional
    public void updateTitle(String id, String title) {
        convRepo.findById(id).ifPresent(c -> { c.setTitle(title); c.setUpdatedAt(System.currentTimeMillis()); convRepo.save(c); });
    }

    public List<Message> getMessages(String convId) { return msgRepo.findByConversationIdOrderByTimestampAsc(convId); }
    private String uid() { return UUID.randomUUID().toString().replace("-", "").substring(0, 16); }
}
