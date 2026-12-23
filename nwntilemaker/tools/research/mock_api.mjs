// Stand-in for the Messages API: design, then a low review, then a passing one.
// Run it, then set ANTHROPIC_API_KEY=test and ANTHROPIC_BASE_URL=http://127.0.0.1:8931
// so `tileforge auto` can run end to end for free.
import http from "node:http";
const { starterDesign } = await import(new URL("../lib/spec.js", import.meta.url).href);

let reviews = 0;
const design = () => {
  const d = starterDesign("Mock Crystal Cave");
  d.textures.floor = { ...d.textures.floor, pattern: "rough", tint: [0.3, 0.32, 0.4] };
  return d;
};

http.createServer((req, res) => {
  let body = "";
  req.on("data", (c) => (body += c));
  req.on("end", () => {
    const parsed = JSON.parse(body);
    const images = parsed.messages[0].content.filter((b) => b.type === "image");
    let reply;
    if (images.length) {
      reviews++;
      const revised = design();
      revised.geometry.wallHeight = 6;
      reply = reviews === 1
        ? { score: 4, problems: ["Walls feel low for a cavern"], revised }
        : { score: 8, problems: [], revised };
      console.log(`review request ${reviews}: ${images.length} images, largest ${Math.max(...images.map((i) => i.source.data.length))} base64 chars`);
    } else {
      reply = design();
      console.log("design request");
    }
    res.setHeader("content-type", "application/json");
    res.end(JSON.stringify({
      id: "msg_mock", type: "message", role: "assistant", model: parsed.model, stop_reason: "end_turn",
      stop_sequence: null, content: [{ type: "text", text: JSON.stringify(reply) }],
      usage: { input_tokens: 100, output_tokens: 200 },
    }));
  });
}).listen(8931, "127.0.0.1", () => console.log("mock ready"));
