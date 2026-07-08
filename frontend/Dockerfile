FROM node:20-alpine

WORKDIR /app

# 使用淘宝镜像加速 npm 下载
RUN npm config set registry https://registry.npmmirror.com

# 依赖分层缓存（package-lock.json 不存在也能正常复制 package.json）
COPY package.json ./
RUN npm install

# 源码
COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
