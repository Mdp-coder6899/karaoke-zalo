FROM caddy:2.11.9-alpine

# Link may chu o nha (Tailscale Funnel). Doi tren Render: Environment -> UPSTREAM_URL
ENV UPSTREAM_URL=https://desktop-657b6o0.tail1feadc.ts.net

COPY render-proxy/Caddyfile /etc/caddy/Caddyfile

CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
