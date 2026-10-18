Gemini said
Here is the updated debugging log and survival guide as a .md file, now including the critical KafkaConfig.java file you need.

Markdown

# ExpenseService Debugging Log & Survival Guide

**Date:** February 14, 2026
**Environment:** WSL2, Docker Desktop (Windows), Spring Boot 3 (v4.0.2), Java 21

---

## 🛑 The Errors & The Fixes (Lessons Learned)

### 1. The Hibernate Crash (Class Not Found)

**Error:** `java.lang.ClassNotFoundException: org.hibernate.dialect.MySQL8Dialect`
**Cause:** You are using Hibernate 7 (default in Spring Boot 3.x). The class `MySQL8Dialect` was deleted in Hibernate 6/7.
**✅ The Fix:**
Remove the dialect line from `application.properties`. Hibernate 7 is smart enough to auto-detect MySQL 8.3.

```properties
# DELETE THIS LINE:
# spring.jpa.properties.hibernate.dialect=org.hibernate.dialect.MySQL8Dialect
2. The "Ghost" Database (Access Denied / Communication Failure)
Error: Access denied for user 'root'@'localhost' OR Communications link failure
Cause:

Windows vs. Docker: Your Java app on Windows (IntelliJ) tried to connect to a local MySQL on Windows, not the Docker one.

Environment Variables: Windows does not see the environment variables defined in docker-compose.yml.
✅ The Fix:
Hardcode "fallback" defaults in application.properties that work on Windows (localhost, root, password), while keeping the variables for Docker.

Properties
spring.datasource.url=jdbc:mysql://${MYSQL_HOST:localhost}:${MYSQL_PORT:3306}/${MYSQL_DB:expenseservice}...
spring.datasource.username=${MYSQL_USER:root}
3. The "Not a Managed Type" Error
Error: IllegalArgumentException: Not a managed type: class com.expense.expenseService.entities.Expense
Cause: Spring Boot 3 uses Jakarta EE 10, not Java EE. You likely imported javax.persistence.*.
✅ The Fix:
Change all imports in your Entity classes (Expense.java) from javax to jakarta.

Java
import jakarta.persistence.*; // CORRECT
// import javax.persistence.*; // WRONG
4. The Missing Kafka Bean
Error: NoSuchBeanDefinitionException: No bean named 'kafkaListenerContainerFactory' available
Cause: When using custom Deserializers (like ExpenseDeserializer) without a full config class, Spring Boot stops auto-configuring the Kafka listener.
✅ The Fix:
Create a KafkaConfig.java class annotated with @EnableKafka and explicitly define the ConsumerFactory and ConcurrentKafkaListenerContainerFactory beans.

📄 Final "Gold Standard" Configurations
1. KafkaConfig.java (Crucial for Custom Deserializers)
Path: src/main/java/com/expense/expenseService/config/KafkaConfig.java

Java
package com.expense.expenseService.config;

import com.expense.expenseService.consumer.ExpenseDeserializer;
import com.expense.service.dto.ExpenseDto;
import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.annotation.EnableKafka;
import org.springframework.kafka.config.ConcurrentKafkaListenerContainerFactory;
import org.springframework.kafka.core.ConsumerFactory;
import org.springframework.kafka.core.DefaultKafkaConsumerFactory;

import java.util.HashMap;
import java.util.Map;

@Configuration
@EnableKafka
public class KafkaConfig {

    @Value("${spring.kafka.bootstrap-servers}")
    private String bootstrapServers;

    @Value("${spring.kafka.consumer.group-id}")
    private String groupId;

    @Bean
    public ConsumerFactory<String, ExpenseDto> consumerFactory() {
        Map<String, Object> props = new HashMap<>();
        props.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        props.put(ConsumerConfig.GROUP_ID_CONFIG, groupId);
        props.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class);
        props.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, ExpenseDeserializer.class);
        props.put("spring.json.trusted.packages", "*");

        return new DefaultKafkaConsumerFactory<>(props);
    }

    @Bean
    public ConcurrentKafkaListenerContainerFactory<String, ExpenseDto> kafkaListenerContainerFactory() {
        ConcurrentKafkaListenerContainerFactory<String, ExpenseDto> factory =
                new ConcurrentKafkaListenerContainerFactory<>();
        factory.setConsumerFactory(consumerFactory());
        return factory;
    }
}
2. application.properties (Optimized)
Properties
spring.application.name=expenseService
server.port=9820

# --- Kafka ---
spring.kafka.bootstrap-servers=${KAFKA_HOST:localhost}:${KAFKA_PORT:9092}
spring.kafka.consumer.group-id=expense-info-consumer-group
# Note: Deserializer classes are now handled in KafkaConfig.java, but keeping these here implies default behavior
spring.kafka.consumer.key-deserializer=org.apache.kafka.common.serialization.StringDeserializer
spring.kafka.consumer.value-deserializer=com.expense.service.consumer.ExpenseDeserializer
spring.kafka.topic-json.name=expense_service

# --- Database ---
spring.datasource.driver-class-name=com.mysql.cj.jdbc.Driver
# Defaults allow local Windows debugging without Env Vars
spring.datasource.username=${MYSQL_USER:root}
spring.datasource.password=${MYSQL_PASSWORD:password}
spring.datasource.url=jdbc:mysql://${MYSQL_HOST:localhost}:${MYSQL_PORT:3306}/${MYSQL_DB:expenseservice}?useSSL=false&useUnicode=yes&characterEncoding=UTF-8&allowPublicKeyRetrieval=true&createDatabaseIfNotExist=true

# --- Hibernate ---
spring.jpa.show-sql=true
spring.jpa.hibernate.ddl-auto=update
# NO DIALECT LINE HERE!
3. docker-compose.yml (Service Block)
YAML
  expense-service:
    image: expense-service
    container_name: expense-service
    build:
      context: ./expenseService # Path to your code
      dockerfile: Dockerfile
    ports:
      - '9820:9820'
    depends_on:
      - kafka
      - mysql
    environment:
      - MYSQL_HOST=mysql-8.3.0 # Must match container name
      - MYSQL_PORT=3306
      - KAFKA_HOST=kafka      # Must match container name
      - KAFKA_PORT=29092      # Internal Docker port
      - MYSQL_USER=root
      - MYSQL_PASSWORD=password
🛠️ Important Commands
Docker Survival Kit
Run these in the folder containing docker-compose.yml.

Action	Command
Start Everything (Background)	docker-compose up -d
Stop Everything	docker-compose stop
Wipe Data (Nuclear Option)	docker-compose down -v (Removes volumes/database data!)
Rebuild Code & Image	docker-compose up -d --build expense-service
Check Logs	docker logs -f expense-service
Check Ports	docker ps (Look for 0.0.0.0:port->port)
```
