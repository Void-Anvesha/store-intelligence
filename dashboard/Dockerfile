FROM node:20-slim
WORKDIR /app
ARG VITE_API_ROOT=/api/v1
ENV VITE_API_ROOT=$VITE_API_ROOT
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "3000"]
