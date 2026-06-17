package com.tianji.mac.rag;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class Chunker {
    @Value("${rag.chunk-size:512}") private int size;
    @Value("${rag.chunk-overlap:50}") private int overlap;

    public record Chunk(int index, String content) {}

    public List<Chunk> chunk(String text) {
        List<Chunk> list = new ArrayList<>();
        String[] paras = text.split("\\n\\n+");
        StringBuilder cur = new StringBuilder();
        int idx = 0;

        for (String para : paras) {
            para = para.trim();
            if (para.isEmpty()) continue;
            if (cur.length() > 0 && cur.length() + para.length() > size) {
                list.add(new Chunk(idx++, cur.toString()));
                String prev = cur.toString();
                cur.setLength(0);
                if (prev.length() > overlap) cur.append(prev.substring(prev.length() - overlap));
            }
            if (cur.length() > 0) cur.append("\n\n");
            cur.append(para);
            while (cur.length() >= size) {
                String c = cur.toString();
                int cut = size;
                for (int i = size; i >= size - overlap && i > 0; i--)
                    if (".。!！？\n".indexOf(c.charAt(i)) >= 0) { cut = i + 1; break; }
                list.add(new Chunk(idx++, c.substring(0, cut)));
                cur.setLength(0);
                cur.append(c.substring(cut).trim());
            }
        }
        if (cur.length() > 0) list.add(new Chunk(idx, cur.toString()));
        return list;
    }
}
