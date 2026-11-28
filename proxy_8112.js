const http = require('http');

const PROXY_PORT = Number(process.env.PROXY_PORT || 8120);
const HUD_PORT = Number(process.env.HUD_PORT || 8112);
const CAR_PORT = Number(process.env.CAR_PORT || 8113);

const server = http.createServer((req, res) => {
  const isCarApi =
    req.url.startsWith('/api/flying-car/step') ||
    req.url.startsWith('/api/car/state');
  const targetPort = isCarApi ? CAR_PORT : HUD_PORT;

  const proxyReq = http.request(
    {
      hostname: '127.0.0.1',
      port: targetPort,
      path: req.url,
      method: req.method,
      headers: { ...req.headers, host: `127.0.0.1:${targetPort}` },
    },
    (proxyRes) => {
      res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
      proxyRes.pipe(res);
    }
  );

  proxyReq.on('error', (err) => {
    res.writeHead(502, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Upstream unavailable', detail: err.message }));
  });

  req.pipe(proxyReq);
});

server.listen(PROXY_PORT, '127.0.0.1', () => {
  console.log(`Proxy listening on http://127.0.0.1:${PROXY_PORT} -> HUD :${HUD_PORT}, CAR :${CAR_PORT}`);
});
