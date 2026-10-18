# 🐳 Docker Notes

---

## To start or stop Docker

```bash
sudo service docker start
sudo service docker stop
Restart / Status
sudo service docker restart
sudo service docker status
Process Status
# ps = process status
# In Docker land → it means “show running containers”
docker ps
Docker Images
# all docker images your system has
docker images
Check if Docker is Working Fine
# checks if docker has local image of it otherwise pull it and run
docker run hello-world
Run Image
# docker run image_name
# docker run image_id
# both are same
Search Images on Docker Hub
# check relevant search result from docker hub
docker search mysql   # (search query likho)
Container Listing
docker ps     # shows only running containers
docker ps -a  # shows all containers (running + stopped + exited)
Use -a when a container “disappears” but still exists
Run Container with Name
# here -d runs it in background (detached) from the image
docker run --name customContainername -d imageid_or_name
run → image
exec → container
Execute Inside Container
# to start the container on terminal
docker exec -it container_id command


# to ask me the password
docker exec -it container_id -p


# to open the bash terminal inside the container
docker exec -it container_id bash
Inspect Container
# all inspection details of the container
docker inspect container_id
Stop Containers
docker stop <container-id/container-name/container-id-starting-letters>


# stop multiple containers
docker stop <c-1> <c-2> <c-3> .....
Remove Containers
# deletes a stopped container from your system (image stays untouched)
docker rm container_id


# remove multiple containers
docker rm <c-1> <c-2> <c-3> .....
Remove Images
# remove image from your system
docker rmi image_id


# remove multiple images
docker rmi <i-1> <i-2> <i-3> .....
Container Logs
# to see the logs of the container
docker logs container_id
Making a Docker Image
Java File
# first select the directory
touch Test.java   # create
vi Test.java      # type
cat Test.java     # recheck the code
Dockerfile
touch Dockerfile
# put some code with base image
FROM eclipse-temurin:21
# This image itself will be based on some OS like
# it’s based on debian distribution of linux


WORKDIR /usr/src/myapp
COPY . /usr/src/myapp
RUN javac Test.java
CMD ["java", "Test"]
Build the Image
# same folder
docker build -t myjavaapp .
docker images   # check the image created or not
docker run --name javaapp myjavaapp
Spring Boot App Dockerise
./gradlew clean build
put the jar file in Dockerfile folder
.jar file is in build/bin/.... .jar
Dockerfile for Spring Boot
# first remove the older docker file
rm -rf Dockerfile
FROM eclipse-temurin:21
WORKDIR /usr/src/myapp
COPY . /usr/src/myapp
CMD ["java", "-jar", "demodockerexample-0.0.1-SNAPSHOT.jar"]
EXPOSE 9590
Build & Run Spring Boot Image
docker build -t myjavasb .


docker images


docker run --name examplejavasb -it -d -p 9595:9590 myjavasb
Logs
# to see the logs of the container of java sb
docker logs container_id

🎉 it worked !!!



---


If you want next:
- same thing but **one-page Docker cheatsheet**
- or **Docker + MySQL + Spring Boot notes**
- or **interview-ready Docker commands**


Just say it.
```
