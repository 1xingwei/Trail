package com.tianji.mac.event;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data @Builder
@NoArgsConstructor @AllArgsConstructor
public class AgentEvent {
    private String type;
    private String content;
    private String tool;
    private String result;
    private String error;
}
