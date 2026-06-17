package com.tianji.mac.llm.types;

import lombok.Data;
import java.util.List;

@Data
public class EmbeddingResponse {
    private List<Datum> data;
    @Data
    public static class Datum {
        private List<Float> embedding;
    }
}
