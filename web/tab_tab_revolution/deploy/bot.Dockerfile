FROM mcr.microsoft.com/playwright:v1.55.0-noble

WORKDIR /bot

COPY deploy/bot/package.json /bot/package.json
RUN npm install --omit=dev

COPY deploy/bot /bot

CMD ["node", "bot.js"]
