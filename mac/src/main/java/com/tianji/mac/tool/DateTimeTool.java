package com.tianji.mac.tool;

import org.springframework.stereotype.Component;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Map;

@Component
public class DateTimeTool implements AgentTool {
    @Override public String name() { return "datetime"; }
    @Override public String description() { return "获取当前日期和时间"; }
    @Override public Map<String, Object> parameters() { return Map.of("type", "object", "properties", Map.of()); }

    @Override public String execute(Map<String, Object> params) {
        var now = LocalDateTime.now();
        String[] wd = {"日","一","二","三","四","五","六"};
        return "当前时间: " + now.format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")) +
               " (星期" + wd[now.getDayOfWeek().getValue() % 7] + ")";
    }
}
