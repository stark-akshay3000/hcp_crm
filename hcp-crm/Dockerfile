FROM node:18-alpine

WORKDIR /app

# install deps
COPY package.json package-lock.json ./
RUN npm install

# copy app
COPY . .

# build app
RUN npm run build

EXPOSE 3000

CMD ["npm", "run", "start"]