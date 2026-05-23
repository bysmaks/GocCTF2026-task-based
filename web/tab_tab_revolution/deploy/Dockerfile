FROM node:22-bookworm-slim

WORKDIR /app

COPY deploy/app/package.json /app/package.json
RUN npm install --omit=dev

COPY deploy/app /app

RUN echo 'goctf{tabs_tabs_tabs_%s}' > /flag.txt

EXPOSE 3000

CMD ["node", "server.js"]
