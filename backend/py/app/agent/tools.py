"""LangChain 工具定义"""
import math
import json
from datetime import datetime, timezone
from langchain.tools import tool
from ..core.config import CHUNK_SIZE, CHUNK_OVERLAP, TOP_K
from ..core.llm import get_embeddings
from ..rag.vector_store import get_vector_store


@tool
def calculator(expr: str) -> str:
    """
    计算数学表达式。
    输入: 一个数学表达式字符串，例如 "2+3*4" 或 "sqrt(16)" 或 "sin(pi/2)"。
    支持 math 模块中的函数（如 sqrt, sin, cos, tan, log, pow 等）和常量（pi, e）。
    """
    try:
        allowed = {"__builtins__": {}}
        allowed.update({
            "abs": abs, "round": round, "min": min, "max": max,
            "sum": sum, "pow": pow, "int": int, "float": float,
            **{k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
        })
        result = eval(expr, allowed)
        return str(result)
    except Exception as e:
        return f"计算错误: {str(e)}"


@tool
def datetime_now(_: str = "") -> str:
    """
    获取当前日期和时间。
    无需参数，返回格式化的当前日期时间字符串。
    """
    now = datetime.now()
    wd = ["一", "二", "三", "四", "五", "六", "日"]
    return now.strftime("%Y年%m月%d日 %H:%M:%S") + f" (星期{wd[now.weekday()]})"


@tool
async def web_search(query: str) -> str:
    """
    搜索互联网获取实时信息。
    输入: 搜索关键词。
    输出: 搜索结果摘要。
    """
    try:
        import urllib.request
        import urllib.parse
        import asyncio

        encoded = urllib.parse.quote(query)
        # 尝试 DuckDuckGo，失败则用百度
        for engine in ["ddg", "baidu"]:
            try:
                if engine == "ddg":
                    url = f"https://lite.duckduckgo.com/lite/?q={encoded}"
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
                    # 使用 run_in_executor 避免阻塞事件循环
                    loop = asyncio.get_running_loop()
                    resp = await loop.run_in_executor(None, lambda: urllib.request.urlopen(req, timeout=8))
                    html = resp.read().decode("utf-8", errors="ignore")
                    from html.parser import HTMLParser

                    class ResultParser(HTMLParser):
                        def __init__(self):
                            super().__init__()
                            self.results = []
                            self.current = {}
                            self.in_link = False
                            self.in_desc = False
                            self.link_text = ""

                        def handle_starttag(self, tag, attrs):
                            attrs_dict = dict(attrs)
                            if tag == "a" and "result-link" in attrs_dict.get("class", ""):
                                self.in_link = True
                                self.current = {"url": attrs_dict.get("href", "")}
                            elif tag == "td" and "result-snippet" in attrs_dict.get("class", ""):
                                self.in_desc = True

                        def handle_data(self, data):
                            if self.in_link:
                                self.link_text += data
                            elif self.in_desc:
                                self.current["snippet"] = data.strip()

                        def handle_endtag(self, tag):
                            if tag == "a" and self.in_link:
                                self.in_link = False
                                self.current["title"] = self.link_text.strip()
                                self.link_text = ""
                            elif tag == "td" and self.in_desc:
                                self.in_desc = False
                                if self.current.get("title") and self.current.get("snippet"):
                                    self.results.append(dict(self.current))
                                self.current = {}

                    parser = ResultParser()
                    parser.feed(html)
                    if parser.results:
                        lines = []
                        for i, r in enumerate(parser.results[:5], 1):
                            lines.append(f"{i}. {r.get('title', '')}")
                            lines.append(f"   {r.get('snippet', '')}")
                            lines.append(f"   {r.get('url', '')}")
                        return "\n".join(lines)
                else:
                    # 百度搜索作为备选
                    url = f"https://www.baidu.com/s?wd={encoded}"
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
                    loop = asyncio.get_running_loop()
                    resp = await loop.run_in_executor(None, lambda: urllib.request.urlopen(req, timeout=8))
                    html = resp.read().decode("utf-8", errors="ignore")
                    # 简单提取摘要
                    import re
                    snippets = re.findall(r'<span class="content-right_[^"]*">([^<]+)</span>', html)
                    if snippets:
                        lines = [f"关于 '{query}' 的搜索结果:"]
                        for i, s in enumerate(snippets[:5], 1):
                            lines.append(f"{i}. {s.strip()}")
                        return "\n".join(lines)
            except Exception:
                continue

        return (
            f"🔍 **关于「{query}」的搜索结果**\n\n"
            "> ⚠️ 很抱歉，当前搜索服务暂时不可用，可能是网络波动或搜索引擎暂时限制了访问。\n\n"
            "**你可以尝试：**\n"
            "- 稍等片刻后重新提问\n"
            "- 换一种更具体的关键词描述\n"
            "- 直接告诉我你的需求，我会基于已有知识尽力帮你解答"
        )
    except Exception as e:
        err = str(e)
        if "time" in err.lower():
            hint = "请求超时，请检查网络连接或稍后重试"
        else:
            hint = err
        return (
            f"🔍 **搜索遇到问题**\n\n"
            f"> 😕 搜索「{query}」时遇到了一点小麻烦。\n\n"
            f"**可能的原因：**\n"
            f"- 网络连接不稳定\n"
            f"- 搜索引擎暂时不可用\n\n"
            f"**建议：**\n"
            f"- 稍后重试\n"
            f"- 直接描述你的问题，我会尽力基于已有知识回答\n\n"
            f"<sub>技术细节：{hint}</sub>"
        )


@tool
def rag_search(query: str) -> str:
    """
    从已上传的文档中检索相关信息。
    输入: 搜索查询文本。
    输出: 文档中与查询相关的文本片段。
    """
    try:
        vs = get_vector_store(get_embeddings())
        docs = vs.similarity_search(query, k=TOP_K)
        if not docs:
            return "未在已上传文档中找到相关信息。"
        results = []
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("source", "未知文档")
            results.append(f"[片段 {i} - 来源: {source}]")
            results.append(doc.page_content[:500])
        return "\n".join(results)
    except Exception as e:
        return f"文档检索失败: {str(e)}"


TOOLS = [calculator, datetime_now, web_search, rag_search]
