README.md

# EXPENSE_TRACKER – Docker + WSL2 Setup (Learning Notes)

This README documents **everything I learned while setting up** the Expense Tracker system using **Docker, WSL2, MySQL, Kafka, and Kong**.

This is **not production documentation**.  
It’s a **personal learning + debugging guide** so I don’t repeat the same mistakes again.

---

## 🧠 Project Components

- **User Service** – Spring Boot
- **Auth Service** – Spring Boot
- **MySQL 8.3** – Database
- **Kafka** – Event streaming
- **Kong** – API Gateway
- **Docker + Docker Compose (v2)**
- **WSL2** – Linux environment on Windows

---

## 1️⃣ Enter Project Directory (WSL2)

```bash
cd /mnt/c/Users/pawan/Desktop/JavaDevPro/EXPENSE_TRACKER
2️⃣ Build the Projects (Gradle)
Normal build (fails)
./gradlew clean build

❌ Fails because tests try to connect to MySQL.

Correct build (skip tests)
./gradlew clean build -x test

✔ JAR files are created successfully.

3️⃣ Prepare JARs for Docker
Create folder
mkdir -p Jars
Move JARs
mv Userservice/build/libs/Userservice-0.0.1-SNAPSHOT.jar Jars/
mv AuthService1/app/build/libs/app-0.0.1-SNAPSHOT.jar Jars/
4️⃣ Docker Compose (IMPORTANT)

❌ Old command (don’t use):

docker-compose up

✅ Correct command (Compose v2):

docker compose -f services.yml up -d
5️⃣ Docker Network & DNS Issues (College Wi-Fi)
Problem

Docker Hub blocked

DNS timeout

IPv6 routing broken

Fix: Force IPv4 + DNS
sudo mkdir -p /etc/docker
sudo nano /etc/docker/daemon.json

Paste:

{
  "ipv6": false,
  "dns": ["1.1.1.1", "8.8.8.8"]
}

Restart everything:

wsl --shutdown

(Restart Docker Desktop)

6️⃣ MySQL Container Conflict
Error
container name "mysql-8.3.0" already in use
Fix
docker stop mysql-8.3.0
docker rm mysql-8.3.0
7️⃣ Start All Services
docker compose -f services.yml up -d
8️⃣ Verify Containers
docker ps

Expected:

mysql-8.3.0

user-service

auth-service

kafka

kong

9️⃣ Enter MySQL (Correct Way)

❌ Wrong:

docker exec -it <id> root -p

✅ Correct:

docker exec -it mysql-8.3.0 mysql -u root -p
🔟 Create Databases (New Container)
CREATE DATABASE userservice_db;
CREATE DATABASE authservice_db;
SHOW DATABASES;
EXIT;
1️⃣1️⃣ Why My Databases Disappeared Earlier

I deleted the MySQL container

No Docker volume was used

Containers are temporary

Data inside container was lost

Lesson

Containers die. Volumes remember.

1️⃣2️⃣ Correct MySQL Volume Setup
mysql:
  image: mysql:8.3.0
  container_name: mysql-8.3.0
  restart: always
  environment:
    MYSQL_ROOT_PASSWORD: password
  ports:
    - "3306:3306"
  volumes:
    - mysql-db:/var/lib/mysql


volumes:
  mysql-db:
1️⃣3️⃣ Auth Service DB Connection Error
Error
Communications link failure
Connection refused
Root Cause

Used localhost inside Docker

Fix

Inside Docker, services talk by service name, not localhost.

spring.datasource.url=jdbc:mysql://mysql-8.3.0:3306/authservice_db
spring.datasource.username=root
spring.datasource.password=password
1️⃣4️⃣ Kafka Connectivity Issue
Problem

Containers couldn’t talk to Kafka

Host tools also failed

Fix: Two listeners
KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://kafka:29092,PLAINTEXT_HOST://localhost:9092
KAFKA_LISTENERS=PLAINTEXT://:29092,PLAINTEXT_HOST://:9092
Used by	Address
Docker services	kafka:29092
Host / CLI	localhost:9092
1️⃣5️⃣ Kong 400 Error (HTTP vs HTTPS)
Error
400 The plain HTTP request was sent to HTTPS port
Kong Ports (My Setup)
Purpose	Port
HTTP Proxy	8005
HTTPS Proxy	8443
Admin API	7990
Fix

Use:

http://localhost:8005

NOT:

http://localhost:8443
1️⃣6️⃣ Kong Path Stripping Issue
Problem

Kong removed request paths like:

/auth/v1/signup → /
Fix (config/kong.yml)
_format_version: "2.1"


services:
- name: auth-service
  url: http://auth-service:9898
  routes:
  - paths:
      - /auth/v1/signup
    strip_path: false


- name: user-service
  url: http://user-service:9810
  routes:
  - paths:
      - /user/v1/getUser
    strip_path: false
1️⃣7️⃣ Restart After Config Changes
docker compose down
docker compose up -d --build
1️⃣8️⃣ Verification
Logs
docker logs user-service
docker logs auth-service
docker logs mysql-8.3.0
Network test
docker exec -it auth-service ping mysql-8.3.0
1️⃣9️⃣ Final API Test (Working)
curl -X POST http://localhost:8005/auth/v1/signup \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"password"}'
✅ Final Understanding

localhost inside Docker = wrong

Docker services talk via service names

Databases must use volumes

Kafka needs internal + external listeners

Kong ports must match protocol

docker compose is the correct command

🧠 Why this README exists

I wrote this so that:

I remember why things broke

I don’t panic next time

I can debug faster in future projects

If it feels messy — that’s okay.
Learning infrastructure is messy at first.

End of README



---


If you want next, I can:
- simplify this further into a **1-page cheat sheet**
- add **comments directly inside `services.yml`**
- help you rewrite this after 1 month (you’ll understand it better then)


Just say 👍
```
