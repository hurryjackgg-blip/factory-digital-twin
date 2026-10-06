FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /workspace
COPY services/backend/pom.xml services/backend/pom.xml
COPY services/backend/src services/backend/src
RUN mvn -f services/backend/pom.xml -DskipTests package

FROM eclipse-temurin:17-jre
WORKDIR /app
COPY --from=build /workspace/services/backend/target/*.jar app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
