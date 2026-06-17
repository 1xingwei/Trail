package com.tianji.mac.tool;

import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class CalculatorTool implements AgentTool {
    @Override public String name() { return "calculator"; }
    @Override public String description() { return "执行数学计算，支持加减乘除、幂运算、三角函数等"; }

    @Override public Map<String, Object> parameters() {
        return Map.of("type", "object",
            "properties", Map.of("expression", Map.of("type", "string", "description", "数学表达式，如 '2+3*4'")),
            "required", List.of("expression"));
    }

    @Override public String execute(Map<String, Object> params) {
        String expr = (String) params.getOrDefault("expression", "");
        if (expr.isEmpty()) return "错误: 表达式为空";
        try { return expr + " = " + fmt(eval(expr)); }
        catch (Exception e) { return "计算错误: " + e.getMessage(); }
    }

    private double eval(String e) {
        e = e.replace(" ", "").replace("pi", String.valueOf(Math.PI));
        e = fn(e, "sqrt", Math::sqrt); e = fn(e, "sin", Math::sin); e = fn(e, "cos", Math::cos);
        return addSub(e);
    }

    private String fn(String e, String name, java.util.function.DoubleUnaryOperator f) {
        String p = name + "(";
        while (e.contains(p)) {
            int s = e.indexOf(p), d = findParen(e, s + p.length() - 1);
            double v = addSub(e.substring(s + p.length(), d));
            e = e.substring(0, s) + fmt(v) + e.substring(d + 1);
        }
        return e;
    }

    private int findParen(String s, int o) {
        int d = 1;
        for (int i = o + 1; i < s.length(); i++) {
            if (s.charAt(i) == '(') d++; else if (s.charAt(i) == ')') { d--; if (d == 0) return i; }
        }
        throw new IllegalArgumentException("Unmatched paren");
    }

    private double addSub(String e) {
        if (e.contains("^")) { int i = e.lastIndexOf('^'); return Math.pow(mulDiv(e.substring(0, i)), addSub(e.substring(i + 1))); }
        for (int i = e.length() - 1; i > 0; i--) {
            char c = e.charAt(i);
            if ((c == '+' || c == '-') && !isOp(e.charAt(i - 1)))
                return c == '+' ? addSub(e.substring(0, i)) + mulDiv(e.substring(i + 1)) : addSub(e.substring(0, i)) - mulDiv(e.substring(i + 1));
        }
        return mulDiv(e);
    }

    private double mulDiv(String e) {
        for (int i = e.length() - 1; i > 0; i--) {
            char c = e.charAt(i);
            if ((c == '*' || c == '/') && !isOp(e.charAt(i - 1))) {
                double l = mulDiv(e.substring(0, i)), r = unary(e.substring(i + 1));
                return c == '*' ? l * r : (r != 0 ? l / r : 0);
            }
        }
        return unary(e);
    }

    private double unary(String e) {
        if (e.startsWith("(") && e.endsWith(")")) return addSub(e.substring(1, e.length() - 1));
        if (e.startsWith("-")) return -unary(e.substring(1));
        return Double.parseDouble(e);
    }

    private boolean isOp(char c) { return c == '+' || c == '-' || c == '*' || c == '/' || c == '^'; }
    private String fmt(double d) {
        if (d == (long) d) return String.valueOf((long) d);
        return String.format("%.6f", d).replaceAll("0+$", "").replaceAll("\\.$", "");
    }
}
