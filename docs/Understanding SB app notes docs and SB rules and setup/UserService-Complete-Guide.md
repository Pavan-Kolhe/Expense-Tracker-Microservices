# 📘 UserService - Complete Technical Documentation

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Application Startup Flow](#application-startup-flow)
3. [Component Deep Dive](#component-deep-dive)
4. [Message Processing Lifecycle](#message-processing-lifecycle)
5. [Database Operations](#database-operations)
6. [Configuration Reference](#configuration-reference)
7. [Error Handling & Troubleshooting](#error-handling--troubleshooting)
8. [Best Practices](#best-practices)

---

## Architecture Overview

### System Context

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│   AuthService   │ ──────> │  Kafka Broker   │ ──────> │  UserService    │
│  (Producer)     │  JSON   │  Topic:         │  JSON   │  (Consumer)     │
│                 │         │  user_service   │         │                 │
└─────────────────┘         └─────────────────┘         └────────┬────────┘
                                                                  │
                                                                  ▼
                                                         ┌─────────────────┐
                                                         │  MySQL Database │
                                                         │  Table: users   │
                                                         └─────────────────┘
```

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Framework** | Spring Boot 3.x | Application framework |
| **Messaging** | Apache Kafka | Event streaming |
| **Serialization** | Jackson | JSON processing |
| **ORM** | Hibernate/JPA | Object-relational mapping |
| **Database** | MySQL 8+ | Data persistence |
| **Connection Pool** | HikariCP | Database connection management |
| **Build Tool** | Gradle | Dependency & build management |

### Project Structure

```
Userservice/
├── src/
│   ├── main/
│   │   ├── java/expensetracker/Userservice/
│   │   │   ├── UserserviceApplication.java
│   │   │   ├── config/
│   │   │   │   ├── KafkaConsumerConfig.java
│   │   │   │   └── UserServiceConfig.java
│   │   │   ├── consumer/
│   │   │   │   └── AuthServiceConsumer.java
│   │   │   ├── controller/
│   │   │   │   └── UserController.java
│   │   │   ├── deserializer/
│   │   │   │   └── UserInfoDeserializer.java
│   │   │   ├── entities/
│   │   │   │   ├── UserInfo.java
│   │   │   │   └── UserInfoDto.java
│   │   │   ├── repository/
│   │   │   │   └── UserRepository.java
│   │   │   └── service/
│   │   │       └── UserService.java
│   │   └── resources/
│   │       └── application.properties
│   └── test/
└── build.gradle
```

---

## Application Startup Flow

### Phase 1: JVM & Spring Initialization

#### Step 1.1: Entry Point

**File:** `UserserviceApplication.java`

```java
package expensetracker.Userservice;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.kafka.annotation.EnableKafka;

@SpringBootApplication
@EnableKafka  // ← CRITICAL: Enables Kafka listener detection
public class UserserviceApplication {
    public static void main(String[] args) {
        SpringApplication.run(UserserviceApplication.class, args);
    }
}
```

**What Happens:**

1. **JVM starts** and loads the main class
2. **@SpringBootApplication** triggers:
   - Component scanning in `expensetracker.Userservice` package
   - Auto-configuration based on classpath dependencies
   - ApplicationContext creation (IoC container)
3. **@EnableKafka** triggers:
   - Scanning for `@KafkaListener` annotations
   - Registration of Kafka infrastructure beans
   - Kafka listener container factory setup

**Console Output:**
```
  .   ____          _            __ _ _
 /\\ / ___'_ __ _ _(_)_ __  __ _ \ \ \ \
( ( )\___ | '_ | '_| | '_ \/ _` | \ \ \ \
 \\/  ___)| |_)| | | | | || (_| |  ) ) ) )
  '  |____| .__|_| |_|_| |_\__, | / / / /
 =========|_|==============|___/=/_/_/_/
 :: Spring Boot ::                (v3.x.x)

INFO  Starting UserserviceApplication...
```

---

#### Step 1.2: Configuration Loading

**File:** `src/main/resources/application.properties`

```properties
# Application Identity
spring.application.name=Userservice

# Kafka Configuration
spring.kafka.bootstrap-servers=${KAFKA_HOST:localhost}:${KAFKA_PORT:9092}
spring.kafka.consumer.group-id=userinfo-consumer-group
spring.kafka.consumer.auto-offset-reset=earliest
spring.kafka.topic-json.name=user_service

# Kafka Performance Tuning
spring.kafka.consumer.properties.max.poll.interval.ms=300000
spring.kafka.consumer.properties.session.timeout.ms=45000

# Database Configuration
spring.datasource.driver-class-name=com.mysql.cj.jdbc.Driver
spring.datasource.url=jdbc:mysql://${MYSQL_HOST:localhost}:${MYSQL_PORT:3306}/${MYSQL_DB:userservice}
spring.datasource.username=root
spring.datasource.password=password

# JPA/Hibernate Configuration
spring.jpa.show-sql=true
spring.jpa.hibernate.ddl-auto=update

# Connection Pool (HikariCP)
spring.datasource.hikari.maximum-pool-size=20
spring.datasource.hikari.minimum-idle=10

# Server Configuration
server.port=9810

# Logging
logging.level.org.apache.kafka=INFO
logging.level.org.springframework.kafka=INFO
```

**Property Resolution:**

```
${KAFKA_HOST:localhost} means:
1. Look for environment variable KAFKA_HOST
2. If not found, use default value "localhost"

Result: spring.kafka.bootstrap-servers = "localhost:9092"
```

**Console Output:**
```
INFO  The following 1 profile is active: "default"
INFO  Loading properties from application.properties
```

---

### Phase 2: Database Initialization

#### Step 2.1: HikariCP Connection Pool Setup

**What Spring Boot Auto-Configuration Does:**

```
1. Detects spring.datasource.url in properties
2. Finds HikariCP on classpath
3. Creates HikariDataSource bean automatically
4. Configures connection pool:
   - maximum-pool-size: 20 connections
   - minimum-idle: 10 connections
   - connection-timeout: 30000ms (default)
```

**Console Output:**
```
INFO  HikariPool-1 - Starting...
INFO  HikariPool-1 - Added connection com.mysql.cj.jdbc.ConnectionImpl@1a2b3c4d
INFO  HikariPool-1 - Start completed.
```

**What This Means:**

- 10 database connections are created immediately (minimum-idle)
- Pool can grow to 20 connections under load
- Connections are reused (pooled) to avoid overhead
- Idle connections are kept alive with periodic validation

---

#### Step 2.2: Hibernate/JPA Initialization

**Entity Discovery:**

Spring scans for `@Entity` classes and finds:

**File:** `UserInfo.java`

```java
package expensetracker.Userservice.entities;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "users")
@AllArgsConstructor
@NoArgsConstructor
@Getter
@Setter
@Builder
public class UserInfo {
    
    @Id
    @JsonProperty("user_id")
    @NonNull
    private String userId;

    @JsonProperty("first_name")
    @NonNull
    private String firstName;

    @JsonProperty("last_name")
    @NonNull
    private String lastName;

    @JsonProperty("phone_number")
    @NonNull
    private Long phoneNumber;

    @JsonProperty("email")
    @NonNull
    private String email;

    @JsonProperty("profile_pic")
    private String profilePic;
}
```

**Schema Generation Process:**

```
1. Hibernate reads @Entity annotation
2. Maps class UserInfo to table "users" (@Table)
3. Maps field userId to column user_id (@Id makes it primary key)
4. Checks spring.jpa.hibernate.ddl-auto=update
5. Connects to MySQL and checks if table "users" exists
6. If table doesn't exist:
   → Generates CREATE TABLE DDL
   → Executes it
7. If table exists but columns differ:
   → Generates ALTER TABLE DDL
   → Updates schema
```

**Generated SQL (first run):**

```sql
CREATE TABLE users (
    user_id VARCHAR(255) NOT NULL PRIMARY KEY,
    first_name VARCHAR(255) NOT NULL,
    last_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone_number BIGINT NOT NULL,
    profile_pic VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

**Console Output:**
```
Hibernate: 
    create table users (
        user_id varchar(255) not null,
        email varchar(255) not null,
        first_name varchar(255) not null,
        last_name varchar(255) not null,
        phone_number bigint not null,
        profile_pic varchar(255),
        primary key (user_id)
    ) engine=InnoDB
```

---

### Phase 3: Bean Creation & Dependency Injection

#### Step 3.1: Configuration Beans

**File:** `UserServiceConfig.java`

```java
package expensetracker.Userservice.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class UserServiceConfig {
    
    @Bean
    public ObjectMapper objectMapperInit() {
        return new ObjectMapper();
    }
}
```

**Execution Flow:**

```
1. Spring creates UserServiceConfig instance
2. Detects @Bean method: objectMapperInit()
3. Calls the method
4. Stores returned ObjectMapper in ApplicationContext
5. Bean name: "objectMapperInit"
6. Bean available for @Autowired injection
```

**Purpose:** This ObjectMapper is used for general JSON operations in the service layer.

---

#### Step 3.2: Kafka Consumer Configuration

**File:** `KafkaConsumerConfig.java`

```java
package expensetracker.Userservice.config;

import expensetracker.Userservice.deserializer.UserInfoDeserializer;
import expensetracker.Userservice.entities.UserInfoDto;
import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.config.ConcurrentKafkaListenerContainerFactory;
import org.springframework.kafka.core.ConsumerFactory;
import org.springframework.kafka.core.DefaultKafkaConsumerFactory;
import org.springframework.kafka.listener.ContainerProperties;
import org.springframework.kafka.listener.CommonErrorHandler;
import org.springframework.kafka.listener.DefaultErrorHandler;

import java.util.HashMap;
import java.util.Map;

@Configuration
public class KafkaConsumerConfig {

    @Value("${spring.kafka.bootstrap-servers}")
    private String bootstrapServers;

    @Value("${spring.kafka.consumer.group-id}")
    private String groupId;

    @Bean
    public ConsumerFactory<String, UserInfoDto> consumerFactory() {
        Map<String, Object> config = new HashMap<>();
        
        config.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        config.put(ConsumerConfig.GROUP_ID_CONFIG, groupId);
        config.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class);
        config.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, UserInfoDeserializer.class);
        config.put(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "earliest");
        config.put(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, true);
        config.put(ConsumerConfig.SESSION_TIMEOUT_MS_CONFIG, 45000);
        config.put(ConsumerConfig.MAX_POLL_INTERVAL_MS_CONFIG, 300000);

        return new DefaultKafkaConsumerFactory<>(config);
    }

    @Bean
    public CommonErrorHandler errorHandler() {
        return new DefaultErrorHandler();
    }

    @Bean
    public ConcurrentKafkaListenerContainerFactory<String, UserInfoDto> 
            kafkaListenerContainerFactory() {
        
        ConcurrentKafkaListenerContainerFactory<String, UserInfoDto> factory = 
            new ConcurrentKafkaListenerContainerFactory<>();
        
        factory.setConsumerFactory(consumerFactory());
        factory.setBatchListener(false);
        factory.getContainerProperties().setAckMode(ContainerProperties.AckMode.RECORD);
        factory.setCommonErrorHandler(errorHandler());
        
        return factory;
    }
}
```

**Configuration Parameters Explained:**

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `BOOTSTRAP_SERVERS_CONFIG` | localhost:9092 | Kafka broker address |
| `GROUP_ID_CONFIG` | userinfo-consumer-group | Consumer group identifier |
| `KEY_DESERIALIZER_CLASS_CONFIG` | StringDeserializer | How to deserialize message keys |
| `VALUE_DESERIALIZER_CLASS_CONFIG` | UserInfoDeserializer | How to deserialize message values (custom) |
| `AUTO_OFFSET_RESET_CONFIG` | earliest | Start from beginning if no offset exists |
| `ENABLE_AUTO_COMMIT_CONFIG` | true | Automatically commit offsets |
| `SESSION_TIMEOUT_MS_CONFIG` | 45000 | Max time without heartbeat before rebalance |
| `MAX_POLL_INTERVAL_MS_CONFIG` | 300000 | Max time between polls before considered dead |

**Bean Creation Flow:**

```
1. Spring injects @Value properties:
   - bootstrapServers = "localhost:9092"
   - groupId = "userinfo-consumer-group"

2. Creates consumerFactory() bean:
   - Builds configuration Map
   - Creates DefaultKafkaConsumerFactory
   - Stores in ApplicationContext

3. Creates errorHandler() bean:
   - DefaultErrorHandler handles consumer errors
   - Retries failed messages

4. Creates kafkaListenerContainerFactory() bean:
   - Links to consumerFactory
   - Sets batch processing: false (one message at a time)
   - Sets ack mode: RECORD (acknowledge after each message)
   - Links error handler
   - This factory will create containers for @KafkaListener methods
```

**Why This Matters:**

The `kafkaListenerContainerFactory` bean is referenced by name in `@KafkaListener` annotations. Spring uses it to create the actual Kafka consumer that listens to topics.

---

#### Step 3.3: Repository Layer

**File:** `UserRepository.java`

```java
package expensetracker.Userservice.repository;

import expensetracker.Userservice.entities.UserInfo;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface UserRepository extends JpaRepository<UserInfo, String> {
    Optional<UserInfo> findByUserId(String userId);
}
```

**What Spring Data JPA Does:**

```
1. Detects @Repository annotation
2. Sees interface extends JpaRepository<UserInfo, String>
   - UserInfo = Entity type
   - String = Primary key type (userId)
3. Creates a PROXY implementation at runtime
4. Implements all JpaRepository methods automatically:
   - save(UserInfo entity)
   - findById(String id)
   - findAll()
   - delete(UserInfo entity)
   - count()
   - etc.
5. Parses method name: findByUserId(String userId)
6. Generates SQL query:
   SELECT * FROM users WHERE user_id = ?
7. Stores proxy bean in ApplicationContext
```

**Available Methods (Auto-Generated):**

```java
// From JpaRepository
userRepository.save(userInfo);           // INSERT or UPDATE
userRepository.findById("user123");      // SELECT by primary key
userRepository.findAll();                 // SELECT * FROM users
userRepository.deleteById("user123");    // DELETE by primary key
userRepository.count();                   // SELECT COUNT(*)

// Custom method
userRepository.findByUserId("user123");  // SELECT * WHERE user_id = ?
```

---

#### Step 3.4: Service Layer

**File:** `UserService.java`

```java
package expensetracker.Userservice.service;

import expensetracker.Userservice.entities.UserInfo;
import expensetracker.Userservice.entities.UserInfoDto;
import expensetracker.Userservice.repository.UserRepository;
import org.springframework.stereotype.Service;

import java.util.Optional;
import java.util.function.Supplier;
import java.util.function.UnaryOperator;

@Service
public class UserService {
    
    private final UserRepository userRepository;

    public UserService(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    public UserInfoDto createOrUpdateUser(UserInfoDto userInfoDto) {
        
        UnaryOperator<UserInfo> updatingUser = user -> {
            return userRepository.save(userInfoDto.transformToUserInfo());
        };

        Supplier<UserInfo> createUser = () -> {
            return userRepository.save(userInfoDto.transformToUserInfo());
        };

        UserInfo userInfo = userRepository.findByUserId(userInfoDto.getUserId())
                .map(updatingUser)
                .orElseGet(createUser);
                
        return new UserInfoDto(
                userInfo.getUserId(),
                userInfo.getFirstName(),
                userInfo.getLastName(),
                userInfo.getPhoneNumber(),
                userInfo.getEmail(),
                userInfo.getProfilePic()
        );
    }

    public UserInfoDto getUser(UserInfoDto userInfoDto) throws Exception {
        Optional<UserInfo> userInfoOpt = userRepository.findByUserId(userInfoDto.getUserId());
        
        if (userInfoOpt.isEmpty()) {
            throw new Exception("User not found");
        }
        
        UserInfo userInfo = userInfoOpt.get();
        return new UserInfoDto(
                userInfo.getUserId(),
                userInfo.getFirstName(),
                userInfo.getLastName(),
                userInfo.getPhoneNumber(),
                userInfo.getEmail(),
                userInfo.getProfilePic()
        );
    }
}
```

**Dependency Injection:**

```
1. Spring creates UserService instance
2. Sees constructor requires UserRepository
3. Finds UserRepository bean in ApplicationContext
4. Injects it via constructor (constructor injection)
5. Stores UserService bean in ApplicationContext
```

**Business Logic Breakdown:**

**createOrUpdateUser() Method:**

```java
// Step 1: Define update strategy (if user exists)
UnaryOperator<UserInfo> updatingUser = user -> {
    return userRepository.save(userInfoDto.transformToUserInfo());
};

// Step 2: Define create strategy (if user doesn't exist)
Supplier<UserInfo> createUser = () -> {
    return userRepository.save(userInfoDto.transformToUserInfo());
};

// Step 3: Check if user exists and apply appropriate strategy
UserInfo userInfo = userRepository.findByUserId(userInfoDto.getUserId())
        .map(updatingUser)      // If exists → update
        .orElseGet(createUser); // If not exists → create
```

**Execution Examples:**

**Scenario 1: New User (First Time Signup)**

```
1. userRepository.findByUserId("auth0|123456")
   → Returns: Optional.empty() (user doesn't exist)

2. Optional.empty().map(updatingUser)
   → Skipped (map doesn't execute on empty Optional)

3. .orElseGet(createUser)
   → Executes createUser supplier
   → Calls userInfoDto.transformToUserInfo()
   → Creates UserInfo object
   → Calls userRepository.save(userInfo)
   → JPA detects: NEW entity (not in persistence context)
   → Hibernate generates INSERT SQL:
   
   INSERT INTO users (user_id, first_name, last_name, email, phone_number, profile_pic)
   VALUES ('auth0|123456', 'John', 'Doe', 'john@example.com', 9876543210, null);

4. Returns saved UserInfo entity
5. Converts to UserInfoDto and returns
```

**Scenario 2: Existing User (Update)**

```
1. userRepository.findByUserId("auth0|123456")
   → Returns: Optional<UserInfo> with existing data

2. Optional.of(existingUser).map(updatingUser)
   → Executes updatingUser function
   → Calls userInfoDto.transformToUserInfo()
   → Creates new UserInfo object
   → Calls userRepository.save(newUserInfo)
   → JPA detects: Entity with this ID EXISTS
   → Hibernate generates UPDATE SQL:
   
   UPDATE users
   SET first_name = 'John',
       last_name = 'Doe',
       email = 'john@example.com',
       phone_number = 9876543210,
       profile_pic = null
   WHERE user_id = 'auth0|123456';

3. Returns updated UserInfo entity
4. Converts to UserInfoDto and returns
```

---

#### Step 3.5: Consumer Layer (Kafka Listener)

**File:** `AuthServiceConsumer.java`

```java
package expensetracker.Userservice.consumer;

import com.fasterxml.jackson.databind.ObjectMapper;
import expensetracker.Userservice.entities.UserInfoDto;
import expensetracker.Userservice.service.UserService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.support.KafkaHeaders;
import org.springframework.messaging.handler.annotation.Header;
import org.springframework.messaging.handler.annotation.Payload;
import org.springframework.stereotype.Service;

@Service
@Slf4j
public class AuthServiceConsumer {

    private final UserService userService;
    private final ObjectMapper objectMapper;

    @Autowired
    public AuthServiceConsumer(UserService userService, ObjectMapper objectMapper) {
        this.userService = userService;
        this.objectMapper = objectMapper;
    }

    @KafkaListener(
        topics = "${spring.kafka.topic-json.name}",
        groupId = "${spring.kafka.consumer.group-id}",
        containerFactory = "kafkaListenerContainerFactory"
    )
    public void listen(@Payload UserInfoDto eventData) {
        log.info("📩 Kafka message received - User: {}, Email: {}", 
                 eventData.getUserId(), eventData.getEmail());
        
        try {
            userService.createOrUpdateUser(eventData);
            log.info("✅ User saved successfully: {}", eventData.getUserId());
        } catch (Exception ex) {
            log.error("❌ Error processing Kafka event for user: {}", 
                     eventData.getUserId(), ex);
        }
    }
}
```

**@KafkaListener Registration Process:**

```
1. Spring creates AuthServiceConsumer instance
2. Injects dependencies:
   - UserService bean
   - ObjectMapper bean
3. @EnableKafka triggers KafkaListenerAnnotationBeanPostProcessor
4. Processor scans AuthServiceConsumer for @KafkaListener
5. Finds listen() method with @KafkaListener annotation
6. Reads annotation attributes:
   - topics = "user_service" (resolved from ${spring.kafka.topic-json.name})
   - groupId = "userinfo-consumer-group"
   - containerFactory = "kafkaListenerContainerFactory"
7. Looks up kafkaListenerContainerFactory bean
8. Creates MessageListenerContainer:
   - Topic: user_service
   - Group ID: userinfo-consumer-group
   - Handler: AuthServiceConsumer.listen()
   - Deserializers from factory config
9. Registers container with Kafka infrastructure
10. Container will be started after all beans are initialized
```

**What Gets Created Behind the Scenes:**

```
KafkaMessageListenerContainer {
  topic: "user_service",
  groupId: "userinfo-consumer-group",
  keyDeserializer: StringDeserializer,
  valueDeserializer: UserInfoDeserializer,
  messageHandler: AuthServiceConsumer::listen,
  errorHandler: DefaultErrorHandler,
  ackMode: RECORD
}
```

---

### Phase 4: Kafka Consumer Startup

#### Step 4.1: Consumer Thread Initialization

**When ApplicationContext completes initialization:**

```
1. All beans are created and wired
2. Kafka listener containers are started
3. For each container:
   a. Creates Kafka Consumer instance
   b. Configures with properties from ConsumerFactory
   c. Connects to Kafka broker
   d. Joins consumer group
   e. Subscribes to topics
   f. Starts polling thread
```

**Console Output:**
```
INFO  [Consumer clientId=consumer-userinfo-consumer-group-1, groupId=userinfo-consumer-group] 
      Discovered group coordinator localhost:9092

INFO  [Consumer clientId=consumer-userinfo-consumer-group-1, groupId=userinfo-consumer-group] 
      (Re-)joining group

INFO  [Consumer clientId=consumer-userinfo-consumer-group-1, groupId=userinfo-consumer-group] 
      Successfully joined group with generation 1

INFO  [Consumer clientId=consumer-userinfo-consumer-group-1, groupId=userinfo-consumer-group] 
      Assigned partitions: [user_service-0]

INFO  [Consumer clientId=consumer-userinfo-consumer-group-1, groupId=userinfo-consumer-group] 
      Setting offset for partition user_service-0 to the committed offset 
      FetchPosition{offset=0, offsetEpoch=Optional.empty}
```

#### Step 4.2: Consumer Group Coordination

**What Happens with Kafka:**

```
1. Consumer sends JOIN_GROUP request to Kafka:
   {
     "group_id": "userinfo-consumer-group",
     "member_id": "consumer-1-uuid",
     "protocol_type": "consumer"
   }

2. Kafka Coordinator responds:
   - Assigns this consumer as group member
   - Assigns partitions (partition assignment strategy)
   - Returns generation ID (for tracking group state)

3. Consumer asks: "What's my last committed offset?"
   
4. Kafka responds:
   - If first time (no offset stored): Use auto.offset.reset=earliest
   - If offset exists: Resume from last committed position

5. Consumer starts polling:
   - Every 500ms (default): "Any new messages?"
   - Sends heartbeat every 3 seconds: "I'm alive!"
```

**Consumer Group State:**

```
Group: userinfo-consumer-group
├── Member: consumer-1-uuid
│   └── Assigned: [user_service-0]
└── Committed Offsets:
    └── user_service-0: offset 0
```

---

### Phase 5: Application Ready

**Console Output:**
```
INFO  Started UserserviceApplication in 8.234 seconds (JVM running for 9.123)
```

**System State:**

```
✅ Spring ApplicationContext initialized
✅ All beans created and wired
✅ Database connection pool ready (10 idle connections)
✅ Hibernate schema created/updated
✅ Kafka consumer connected to broker
✅ Listening to topic: user_service
✅ Ready to process messages
```

**Active Threads:**

```
1. Main thread (waiting)
2. Kafka consumer thread (polling every 500ms)
3. HikariCP housekeeping thread (maintaining connection pool)
4. Hibernate background threads (query plan caching, etc.)
```

---

## Component Deep Dive

### Custom Deserializer

**File:** `UserInfoDeserializer.java`

```java
package expensetracker.Userservice.deserializer;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import expensetracker.Userservice.entities.UserInfoDto;
import lombok.extern.slf4j.Slf4j;
import org.apache.kafka.common.serialization.Deserializer;

import java.nio.charset.StandardCharsets;
import java.util.Map;

@Slf4j
public class UserInfoDeserializer implements Deserializer<UserInfoDto> {

    private ObjectMapper objectMapper;

    public UserInfoDeserializer() {
        this.objectMapper = new ObjectMapper();
        this.objectMapper.setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE);
        this.objectMapper.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
        this.objectMapper.findAndRegisterModules();
    }

    @Override
    public void configure(Map<String, ?> configs, boolean isKey) {
        // ObjectMapper already configured in constructor
    }

    @Override
    public UserInfoDto deserialize(String topic, byte[] data) {
        if (data == null || data.length == 0) {
            log.warn("Received null or empty data from topic: {}", topic);
            return null;
        }

        try {
            return objectMapper.readValue(data, UserInfoDto.class);
        } catch (Exception e) {
            String jsonString = new String(data, StandardCharsets.UTF_8);
            log.error("Failed to deserialize message from topic {}: {}", topic, jsonString, e);
            throw new RuntimeException("Deserialization failed for topic: " + topic, e);
        }
    }

    @Override
    public void close() {
        // No resources to clean up
    }
}
```

**Lifecycle:**

```
1. Instance Creation:
   - Kafka consumer creates instance: new UserInfoDeserializer()
   - Constructor executes:
     a. Creates ObjectMapper
     b. Sets naming strategy to SNAKE_CASE
     c. Configures to ignore unknown properties
     d. Registers modules (for Java 8 date/time, etc.)

2. Configuration:
   - Kafka calls: deserializer.configure(configs, false)
   - We don't need to do anything here (ObjectMapper ready)

3. Per-Message Deserialization:
   - For each message, Kafka calls: deserialize(topic, byteArray)
   - Convert bytes to JSON string
   - ObjectMapper maps JSON to UserInfoDto
   - Return UserInfoDto object

4. Shutdown:
   - Kafka calls: deserializer.close()
   - No cleanup needed
```

**ObjectMapper Configuration Explained:**

```java
objectMapper.setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE);
```

**Purpose:** Maps JSON snake_case to Java camelCase

**Example:**
```
JSON:              Java Field:
"user_id"     →    userId
"first_name"  →    firstName
"last_name"   →    lastName
```

```java
objectMapper.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
```

**Purpose:** Don't throw exception if JSON has extra fields not in UserInfoDto

**Example:**
```json
{
  "user_id": "123",
  "first_name": "John",
  "extra_field": "ignored"  ← This won't cause error
}
```

**Deserialization Process Example:**

**Input (bytes):**
```
[123, 34, 117, 115, 101, 114, 95, 105, 100, 34, ...]
```

**Convert to String:**
```json
{
  "user_id": "auth0|123456",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john@example.com",
  "phone_number": 9876543210,
  "profile_pic": null
}
```

**ObjectMapper Processing:**

```
1. Parse JSON structure
2. For each JSON field:
   a. Convert from snake_case if needed
   b. Find matching Java field in UserInfoDto
   c. Convert JSON value to Java type
   d. Set field value

3. Result:
   UserInfoDto {
     userId = "auth0|123456",
     firstName = "John",
     lastName = "Doe",
     email = "john@example.com",
     phoneNumber = 9876543210L,
     profilePic = null
   }
```

---

### DTO Layer

**File:** `UserInfoDto.java`

```java
package expensetracker.Userservice.entities;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import lombok.*;

@Getter
@Setter
@AllArgsConstructor
@NoArgsConstructor
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
@JsonIgnoreProperties(ignoreUnknown = true)
public class UserInfoDto {

    @JsonProperty("user_id")
    @NonNull
    private String userId;

    @JsonProperty("first_name")
    @NonNull
    private String firstName;

    @JsonProperty("last_name")
    @NonNull
    private String lastName;

    @JsonProperty("phone_number")
    @NonNull
    private Long phoneNumber;

    @JsonProperty("email")
    @NonNull
    private String email;

    @JsonProperty("profile_pic")
    private String profilePic;

    public UserInfo transformToUserInfo() {
        return UserInfo.builder()
                .firstName(firstName)
                .lastName(lastName)
                .userId(userId)
                .email(email)
                .profilePic(profilePic)
                .phoneNumber(phoneNumber)
                .build();
    }
}
```

**Annotations Explained:**

| Annotation | Purpose |
|------------|---------|
| `@Getter` | Lombok generates getters for all fields |
| `@Setter` | Lombok generates setters for all fields |
| `@AllArgsConstructor` | Generates constructor with all fields as parameters |
| `@NoArgsConstructor` | Generates no-args constructor (required for Jackson) |
| `@JsonNaming(SnakeCaseStrategy.class)` | All fields use snake_case in JSON |
| `@JsonIgnoreProperties(ignoreUnknown = true)` | Ignore extra JSON fields |
| `@JsonProperty("field_name")` | Explicit JSON field name mapping |
| `@NonNull` | Lombok null-check (generates null validation) |

**Why Both @JsonNaming AND @JsonProperty?**

```
@JsonNaming: Global strategy (applies to all fields)
@JsonProperty: Field-specific override

Result: Both work together for maximum compatibility
```

**transformToUserInfo() Method:**

```java
public UserInfo transformToUserInfo() {
    return UserInfo.builder()  // ← Uses @Builder from UserInfo class
            .firstName(firstName)
            .lastName(lastName)
            .userId(userId)
            .email(email)
            .profilePic(profilePic)
            .phoneNumber(phoneNumber)
            .build();
}
```

**Purpose:** Convert DTO (Data Transfer Object) to Entity (JPA Entity)

**When Used:**
- Before saving to database
- UserInfoDto is used for Kafka messages
- UserInfo is used for database persistence

---

## Message Processing Lifecycle

### Trigger: New Message in Kafka

**Scenario:** AuthService sends user signup data

**AuthService Action:**
```java
AuthDto authDto = new AuthDto(
    "auth0|123456",
    "John",
    "Doe",
    "john@example.com",
    9876543210L,
    null
);

kafkaTemplate.send("user_service", authDto);
```

**What Kafka Receives:**

```
Topic: user_service
Partition: 0
Offset: 42
Key: null
Value (bytes): [serialized JSON]
Headers:
  __TypeId__: com.authservice.dto.AuthDto
```

**JSON Representation:**
```json
{
  "user_id": "auth0|123456",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john@example.com",
  "phone_number": 9876543210,
  "profile_pic": null
}
```

---

### Step 1: Consumer Polling

**Kafka Consumer Thread (running in background):**

```
Loop (every 500ms):
  1. consumer.poll(Duration.ofMillis(500))
  2. Kafka broker checks: "New messages for group userinfo-consumer-group?"
  3. Broker finds: Message at offset 42 in topic user_service
  4. Returns ConsumerRecords batch
```

**ConsumerRecord Structure:**

```java
ConsumerRecord<String, byte[]> {
  topic: "user_service",
  partition: 0,
  offset: 42,
  timestamp: 1706789123456,
  timestampType: CREATE_TIME,
  key: null,
  value: [123, 34, 117, 115, ...], // JSON bytes
  headers: [
    RecordHeader {
      key: "__TypeId__",
      value: "com.authservice.dto.AuthDto"
    }
  ],
  leaderEpoch: Optional[0]
}
```

---

### Step 2: Deserialization

**Kafka calls your custom deserializer:**

```java
UserInfoDto dto = userInfoDeserializer.deserialize("user_service", valueBytes);
```

**Inside UserInfoDeserializer:**

```
1. Check if data is null/empty → return null if true

2. Convert bytes to String:
   String json = new String(data, StandardCharsets.UTF_8);
   
   Result: 
   {"user_id":"auth0|123456","first_name":"John",...}

3. ObjectMapper.readValue(data, UserInfoDto.class)
   
   Jackson Processing:
   a. Parse JSON into tree structure
   b. For each JSON field:
      - "user_id" (snake_case)
      - Apply naming strategy → "userId" (camelCase)
      - Find field in UserInfoDto class
      - @JsonProperty("user_id") matches!
      - Convert string to String type
      - Set userId = "auth0|123456"
   
   c. Repeat for all fields:
      - "first_name" → firstName = "John"
      - "last_name" → lastName = "Doe"
      - "email" → email = "john@example.com"
      - "phone_number" → phoneNumber = 9876543210L
      - "profile_pic" → profilePic = null

4. Create UserInfoDto instance:
   new UserInfoDto(
     "auth0|123456",
     "John",
     "Doe",
     9876543210L,
     "john@example.com",
     null
   )

5. Return UserInfoDto object
```

**If Deserialization Fails:**

```
try {
    return objectMapper.readValue(data, UserInfoDto.class);
} catch (Exception e) {
    log.error("Failed to deserialize...");
    throw new RuntimeException("Deserialization failed", e);
}

→ Exception thrown
→ Kafka error handler catches it
→ Message is NOT acknowledged
→ Offset not committed
→ Message will be redelivered
```

---

### Step 3: Listener Invocation

**Spring Kafka Framework:**

```
1. Deserialization completed successfully
2. UserInfoDto object ready
3. Invoke @KafkaListener method:
   authServiceConsumer.listen(userInfoDto)
```

**Method Execution:**

```java
@KafkaListener(...)
public void listen(@Payload UserInfoDto eventData) {
    
    // Step 1: Log receipt
    log.info("📩 Kafka message received - User: {}, Email: {}", 
             eventData.getUserId(), eventData.getEmail());
    
    // Console Output:
    // INFO  📩 Kafka message received - User: auth0|123456, Email: john@example.com
    
    try {
        // Step 2: Call service layer
        userService.createOrUpdateUser(eventData);
        
        // Step 3: Log success
        log.info("✅ User saved successfully: {}", eventData.getUserId());
        
        // Console Output:
        // INFO  ✅ User saved successfully: auth0|123456
        
    } catch (Exception ex) {
        // Step 4: Log error if exception occurs
        log.error("❌ Error processing Kafka event for user: {}", 
                 eventData.getUserId(), ex);
        
        // Exception is re-thrown by Spring Kafka error handler
        // Message will NOT be acknowledged
        // Will be redelivered
    }
}
```

---

### Step 4: Service Layer Processing

**Call:** `userService.createOrUpdateUser(eventData)`

**Full Execution Flow:**

```java
public UserInfoDto createOrUpdateUser(UserInfoDto userInfoDto) {
    
    // Define update strategy (functional programming)
    UnaryOperator<UserInfo> updatingUser = user -> {
        return userRepository.save(userInfoDto.transformToUserInfo());
    };

    // Define create strategy
    Supplier<UserInfo> createUser = () -> {
        return userRepository.save(userInfoDto.transformToUserInfo());
    };

    // Execute strategy based on user existence
    UserInfo userInfo = userRepository.findByUserId(userInfoDto.getUserId())
            .map(updatingUser)
            .orElseGet(createUser);
    
    // Convert entity back to DTO
    return new UserInfoDto(...);
}
```

**Detailed Execution (New User Scenario):**

```
Step 1: userRepository.findByUserId("auth0|123456")

  Spring Data JPA:
  1. Generates SQL:
     SELECT u FROM UserInfo u WHERE u.userId = :userId
     
  2. Hibernate translates to native SQL:
     SELECT user_id, first_name, last_name, email, phone_number, profile_pic
     FROM users
     WHERE user_id = 'auth0|123456'
     
  3. JDBC execution:
     a. Get connection from HikariCP pool
     b. Prepare SQL statement
     c. Bind parameter: userId = "auth0|123456"
     d. Execute query
     e. MySQL processes query
     f. Returns ResultSet (empty if user doesn't exist)
     g. Close ResultSet
     h. Return connection to pool
  
  4. JPA maps ResultSet to UserInfo entity (if found)
  5. Returns Optional<UserInfo>
     - If found: Optional.of(userInfo)
     - If not found: Optional.empty()
  
  Result (first signup): Optional.empty()

Step 2: Optional.empty().map(updatingUser)

  - map() operation is not executed on empty Optional
  - Skips to next operation

Step 3: .orElseGet(createUser)

  - orElseGet() executes because Optional was empty
  - Calls createUser supplier:
  
  Supplier<UserInfo> createUser = () -> {
      return userRepository.save(userInfoDto.transformToUserInfo());
  };
  
  Substeps:
  
  3a. userInfoDto.transformToUserInfo()
      
      Returns:
      UserInfo.builder()
          .userId("auth0|123456")
          .firstName("John")
          .lastName("Doe")
          .email("john@example.com")
          .phoneNumber(9876543210L)
          .profilePic(null)
          .build();
  
  3b. userRepository.save(userInfo)
      
      JPA/Hibernate Logic:
      
      1. Check persistence context:
         - Is entity already managed? → No
         - Is entity detached? → No
         - Conclusion: This is a NEW entity
      
      2. Generate INSERT SQL:
         INSERT INTO users (user_id, first_name, last_name, email, phone_number, profile_pic)
         VALUES (?, ?, ?, ?, ?, ?)
      
      3. JDBC Execution:
         a. Get connection from pool
         b. Prepare statement
         c. Bind parameters:
            param1: "auth0|123456"
            param2: "John"
            param3: "Doe"
            param4: "john@example.com"
            param5: 9876543210
            param6: null
         d. Execute INSERT
         e. MySQL inserts row
         f. Return connection to pool
      
      4. Add entity to persistence context (managed state)
      5. Return saved entity
  
  3c. Return saved UserInfo

Step 4: Convert entity to DTO

  return new UserInfoDto(
      userInfo.getUserId(),
      userInfo.getFirstName(),
      userInfo.getLastName(),
      userInfo.getPhoneNumber(),
      userInfo.getEmail(),
      userInfo.getProfilePic()
  );

Step 5: Return DTO to listener
```

**Database State After:**

```sql
SELECT * FROM users;

+------------------+------------+-----------+----------------------+-------------+--------------+
| user_id          | first_name | last_name | email                | phone_number| profile_pic  |
+------------------+------------+-----------+----------------------+-------------+--------------+
| auth0|123456     | John       | Doe       | john@example.com     | 9876543210  | NULL         |
+------------------+------------+-----------+----------------------+-------------+--------------+
```

---

**Detailed Execution (Existing User Scenario):**

```
Step 1: userRepository.findByUserId("auth0|123456")

  SQL:
  SELECT * FROM users WHERE user_id = 'auth0|123456'
  
  Result: 
  UserInfo {
    userId: "auth0|123456",
    firstName: "John",
    lastName: "Smith",  ← Old last name
    email: "john@example.com",
    phoneNumber: 9876543210,
    profilePic: null
  }
  
  Returns: Optional.of(existingUser)

Step 2: Optional.of(existingUser).map(updatingUser)

  - map() executes because Optional has value
  - Calls updatingUser function with existingUser
  
  UnaryOperator<UserInfo> updatingUser = user -> {
      return userRepository.save(userInfoDto.transformToUserInfo());
  };
  
  Note: The 'user' parameter is the existing entity from database,
        but we're not using it! We're creating a fresh entity from DTO.
  
  Substeps:
  
  2a. userInfoDto.transformToUserInfo()
      
      Creates new UserInfo:
      UserInfo {
        userId: "auth0|123456",
        firstName: "John",
        lastName: "Doe",  ← NEW last name from Kafka message
        email: "john@example.com",
        phoneNumber: 9876543210,
        profilePic: null
      }
  
  2b. userRepository.save(newUserInfo)
      
      JPA/Hibernate Logic:
      
      1. Check persistence context:
         - Entity with userId "auth0|123456" already managed? → Yes
         - Compare object references → Different instances
         - Conclusion: This is an UPDATE (ID exists)
      
      2. Hibernate merges entity state:
         - Takes values from new entity
         - Updates managed entity
      
      3. Generate UPDATE SQL:
         UPDATE users
         SET first_name = ?,
             last_name = ?,
             email = ?,
             phone_number = ?,
             profile_pic = ?
         WHERE user_id = ?
      
      4. JDBC Execution:
         a. Get connection from pool
         b. Prepare statement
         c. Bind parameters:
            param1: "John"
            param2: "Doe"       ← Changed from "Smith"
            param3: "john@example.com"
            param4: 9876543210
            param5: null
            param6: "auth0|123456"
         d. Execute UPDATE
         e. MySQL updates row (1 row affected)
         f. Return connection to pool
      
      5. Return managed entity
  
  2c. Return updated UserInfo

Step 3: .orElseGet(createUser)

  - Not executed (Optional has value from map())

Step 4: Convert to DTO and return
```

**Database State After:**

```sql
SELECT * FROM users;

+------------------+------------+-----------+----------------------+-------------+--------------+
| user_id          | first_name | last_name | email                | phone_number| profile_pic  |
+------------------+------------+-----------+----------------------+-------------+--------------+
| auth0|123456     | John       | Doe       | john@example.com     | 9876543210  | NULL         |
+------------------+------------+-----------+----------------------+-------------+--------------+
                                  ^
                                  |
                              Updated!
```

---

### Step 5: Message Acknowledgment

**Back in Listener:**

```java
public void listen(@Payload UserInfoDto eventData) {
    try {
        userService.createOrUpdateUser(eventData);  // ← Just completed
        log.info("✅ User saved successfully: {}", eventData.getUserId());
        
        // Method returns normally (no exception)
        
    } catch (Exception ex) {
        log.error("❌ Error processing", ex);
        // Exception would be re-thrown
    }
}
// Method exits normally
```

**Spring Kafka Framework:**

```
1. Listener method completed without exception
2. Spring Kafka sees: SUCCESS
3. Because ackMode = RECORD (acknowledge per record):
   
   a. Send acknowledgment to Kafka:
      OFFSET_COMMIT request:
      {
        "group_id": "userinfo-consumer-group",
        "topics": [
          {
            "topic": "user_service",
            "partitions": [
              {
                "partition": 0,
                "offset": 43  ← Next offset to read
              }
            ]
          }
        ]
      }
   
   b. Kafka updates consumer group offset:
      Before: user_service-0 → offset 42
      After:  user_service-0 → offset 43
   
   c. This message (offset 42) will NEVER be redelivered
      to this consumer group
```

**Consumer Group State:**

```
Group: userinfo-consumer-group
Topic: user_service
Partition: 0
Committed Offset: 43  ← Updated

Messages:
- Offset 0-41: Already processed
- Offset 42: Just processed and committed
- Offset 43+: Next messages to process
```

---

### Step 6: Return to Idle State

```
1. Database transaction committed
2. User data persisted in MySQL
3. JDBC connection returned to HikariCP pool
4. JPA persistence context cleared (if needed)
5. Kafka consumer continues polling:
   
   Loop:
     consumer.poll(500ms)
     "Any new messages at offset 43+?"
     
     If no messages:
       Wait 500ms
       Poll again
     
     If new message:
       Repeat entire process from Step 1
```

---

## Database Operations

### Connection Pool Management

**HikariCP Configuration:**

```properties
spring.datasource.hikari.maximum-pool-size=20
spring.datasource.hikari.minimum-idle=10
```

**Pool Lifecycle:**

```
Startup:
1. HikariCP creates 10 connections immediately (minimum-idle)
2. Each connection:
   - Connects to MySQL: jdbc:mysql://localhost:3306/userservice
   - Authenticates: username=root, password=password
   - Validates: SELECT 1
   - Adds to idle pool

Runtime:
1. Application requests connection:
   repository.save(entity)
   
2. HikariCP:
   - Checks idle pool
   - If idle connection available: Return it
   - If no idle connection and total < 20: Create new connection
   - If no idle connection and total = 20: Wait (with timeout)

3. Application uses connection:
   - Execute SQL
   - Process ResultSet

4. Application returns connection:
   - Connection not closed
   - Returned to idle pool
   - Ready for reuse

Background Tasks:
- Health check: Every 30s, validate idle connections
- Idle timeout: Close connections idle > 10 minutes (if > minimum-idle)
- Max lifetime: Close connections older than 30 minutes and recreate
```

**Connection Lifecycle Example:**

```
Request 1 (Kafka message arrives):
  1. userRepository.findByUserId()
     → Get connection from pool (conn-1)
     → Execute SELECT
     → Return connection to pool
  
  2. userRepository.save()
     → Get connection from pool (possibly conn-1 reused)
     → Execute INSERT/UPDATE
     → Return connection to pool

Request 2 (Another Kafka message):
  1. userRepository.findByUserId()
     → Reuse conn-1 (no new connection created)
     → Execute SELECT
     → Return connection to pool
```

**Benefits:**

- No connection creation overhead per request
- Reuse existing connections
- Limit maximum connections (prevent database overload)
- Automatic connection health checks

---

### JPA/Hibernate Operations

#### Entity Lifecycle

**Entity States:**

```
1. Transient (new)
   - Created with 'new' keyword
   - Not associated with persistence context
   - Not in database
   
   UserInfo user = new UserInfo();
   user.setUserId("123");

2. Managed (persistent)
   - Associated with persistence context
   - Tracked by Hibernate
   - Changes automatically synchronized with database
   
   UserInfo user = userRepository.findById("123").get();
   user.setFirstName("John");  ← Hibernate will detect this change

3. Detached
   - Was managed but persistence context closed
   - Not tracked by Hibernate
   - Changes not automatically saved
   
   UserInfo user = ...; // from previous session
   // Session closed
   user.setFirstName("Jane");  ← Change not tracked

4. Removed
   - Scheduled for deletion
   - Still in persistence context
   - Will be deleted on flush
   
   userRepository.delete(user);
```

**State Transitions:**

```
Transient → Managed:
  repository.save(newUser)
  
Managed → Detached:
  Session closes / Transaction ends
  
Detached → Managed:
  repository.save(detachedUser)  // Merge
  
Managed → Removed:
  repository.delete(user)
  
Removed → (gone):
  Transaction commits
```

#### Persistence Context

**What is it?**

```
Persistence Context = "First-level cache"

In-memory storage of managed entities
- Tracks entity state
- Detects changes (dirty checking)
- Prevents duplicate database access
- Manages entity identity
```

**Example:**

```java
// Within same transaction/session:

UserInfo user1 = userRepository.findById("123").get();
// SQL: SELECT * FROM users WHERE user_id = '123'
// Entity loaded into persistence context

UserInfo user2 = userRepository.findById("123").get();
// NO SQL executed!
// Returns same instance from persistence context

System.out.println(user1 == user2);  // true (same object reference)
```

#### Dirty Checking

**Automatic UPDATE generation:**

```java
@Transactional
public void updateUserName(String userId, String newFirstName) {
    UserInfo user = userRepository.findById(userId).get();
    // Entity is now MANAGED
    // Hibernate takes a snapshot of current state
    
    user.setFirstName(newFirstName);
    // Hibernate detects: firstName changed!
    // Marks entity as "dirty"
    
    // NO explicit save() call needed!
    
    // When transaction commits:
    // Hibernate compares current state vs snapshot
    // Generates UPDATE SQL automatically
    // UPDATE users SET first_name = ? WHERE user_id = ?
}
```

**With explicit save():**

```java
public void updateUserName(String userId, String newFirstName) {
    UserInfo user = userRepository.findById(userId).get();
    user.setFirstName(newFirstName);
    
    userRepository.save(user);
    // save() with existing ID:
    // 1. Hibernate checks: Entity with this ID exists?
    // 2. Yes → This is an UPDATE
    // 3. Merges state if detached
    // 4. Generates UPDATE SQL
}
```

#### Query Generation

**Spring Data JPA Method Name Parsing:**

```java
// Method: findByUserId(String userId)

Spring Data JPA parsing:
1. "find" → SELECT query
2. "By" → WHERE clause follows
3. "UserId" → Field name (converted to snake_case in SQL)

Generated JPQL:
SELECT u FROM UserInfo u WHERE u.userId = :userId

Hibernate translates to SQL:
SELECT user_id, first_name, last_name, email, phone_number, profile_pic
FROM users
WHERE user_id = ?
```

**More Examples:**

```java
// findByEmail(String email)
SELECT u FROM UserInfo u WHERE u.email = :email
→ SELECT * FROM users WHERE email = ?

// findByFirstNameAndLastName(String first, String last)
SELECT u FROM UserInfo u WHERE u.firstName = :firstName AND u.lastName = :lastName
→ SELECT * FROM users WHERE first_name = ? AND last_name = ?

// findByPhoneNumber(Long phone)
SELECT u FROM UserInfo u WHERE u.phoneNumber = :phoneNumber
→ SELECT * FROM users WHERE phone_number = ?

// countByEmail(String email)
SELECT COUNT(u) FROM UserInfo u WHERE u.email = :email
→ SELECT COUNT(*) FROM users WHERE email = ?
```

#### Transaction Management

**@Transactional (if used):**

```java
@Transactional
public void complexOperation() {
    // 1. Transaction begins
    // 2. Get database connection
    // 3. Execute operations
    
    UserInfo user = userRepository.findById("123").get();
    user.setFirstName("John");
    
    // More operations...
    
    // 4. Transaction commits:
    //    a. Hibernate flushes pending changes
    //    b. Generates all SQL (INSERT, UPDATE, DELETE)
    //    c. Executes in batch
    //    d. Commits database transaction
    //    e. Releases connection
    
    // If exception thrown:
    //    - Rollback transaction
    //    - No database changes
}
```

**Without @Transactional (auto-commit mode):**

```java
public void simpleOperation() {
    // Each repository method has its own transaction
    
    userRepository.save(user);
    // Transaction 1: BEGIN → INSERT → COMMIT
    
    userRepository.findById("123");
    // Transaction 2: BEGIN → SELECT → COMMIT
}
```

---

## Configuration Reference

### application.properties Complete Reference

```properties
# ============================================
# APPLICATION IDENTITY
# ============================================
spring.application.name=Userservice
# - Used in logging, monitoring, service discovery
# - Shows in console logs

# ============================================
# KAFKA CONSUMER CONFIGURATION
# ============================================

# Kafka Broker Address
spring.kafka.bootstrap-servers=${KAFKA_HOST:localhost}:${KAFKA_PORT:9092}
# - Format: host:port or host1:port1,host2:port2 (multiple brokers)
# - Environment variable substitution with defaults
# - Examples:
#   - localhost:9092 (development)
#   - kafka-broker-1:9092,kafka-broker-2:9092 (production cluster)

# Consumer Group ID
spring.kafka.consumer.group-id=userinfo-consumer-group
# - Identifies this consumer group
# - Multiple consumers with same group ID = load balancing
# - Different group ID = separate independent consumers
# - Kafka tracks offset per group

# Offset Reset Policy
spring.kafka.consumer.auto-offset-reset=earliest
# Options:
#   - earliest: Start from beginning if no offset exists
#   - latest: Start from end (only new messages)
#   - none: Throw exception if no offset exists
# Use case: earliest ensures no messages are missed

# Topic Name
spring.kafka.topic-json.name=user_service
# - Custom property (not Spring Boot standard)
# - Used in @KafkaListener: topics = "${spring.kafka.topic-json.name}"
# - Allows easy topic name changes

# Session Timeout
spring.kafka.consumer.properties.session.timeout.ms=45000
# - Max time without heartbeat before consumer considered dead
# - If exceeded: Kafka triggers rebalance
# - Default: 10000 (10 seconds)
# - Increased to 45s for slower processing

# Max Poll Interval
spring.kafka.consumer.properties.max.poll.interval.ms=300000
# - Max time between poll() calls
# - If exceeded: Consumer considered dead, rebalance triggered
# - Default: 300000 (5 minutes)
# - Increase if message processing takes long

# ============================================
# DATABASE CONFIGURATION
# ============================================

# JDBC Driver
spring.datasource.driver-class-name=com.mysql.cj.jdbc.Driver
# - MySQL Connector/J 8.x driver
# - Supports MySQL 5.6+

# Database URL
spring.datasource.url=jdbc:mysql://${MYSQL_HOST:localhost}:${MYSQL_PORT:3306}/${MYSQL_DB:userservice}?useSSL=false&useUnicode=yes&characterEncoding=UTF-8&allowPublicKeyRetrieval=true
# Format: jdbc:mysql://host:port/database?parameters
# Parameters explained:
#   - useSSL=false: Disable SSL (development only!)
#   - useUnicode=yes: Enable Unicode support
#   - characterEncoding=UTF-8: Character encoding
#   - allowPublicKeyRetrieval=true: Allow public key retrieval for auth

# Database Credentials
spring.datasource.username=root
spring.datasource.password=password
# WARNING: Don't hardcode in production!
# Use environment variables or secret management

# ============================================
# JPA/HIBERNATE CONFIGURATION
# ============================================

# Show SQL in Console
spring.jpa.show-sql=true
# - Prints generated SQL to console
# - Development/debugging only
# - Set to false in production

# Schema Generation Strategy
spring.jpa.hibernate.ddl-auto=update
# Options:
#   - none: No schema generation
#   - validate: Validate schema matches entities
#   - update: Update schema to match entities (safe, doesn't drop)
#   - create: Create schema, drop existing
#   - create-drop: Create on startup, drop on shutdown
# Recommendation:
#   - Development: update
#   - Production: validate (use migration tools like Flyway/Liquibase)

# ============================================
# CONNECTION POOL (HikariCP)
# ============================================

# Maximum Pool Size
spring.datasource.hikari.maximum-pool-size=20
# - Max number of connections in pool
# - Higher = more concurrent requests
# - Too high = resource exhaustion
# - Formula: (core_count * 2) + effective_spindle_count

# Minimum Idle Connections
spring.datasource.hikari.minimum-idle=10
# - Connections maintained when idle
# - Ready for immediate use
# - Lower = more connection creation overhead
# - Higher = more resources used when idle

# Other HikariCP Properties (not shown but available):
# spring.datasource.hikari.connection-timeout=30000  # Wait time for connection (ms)
# spring.datasource.hikari.idle-timeout=600000       # Max idle time (ms)
# spring.datasource.hikari.max-lifetime=1800000      # Max connection lifetime (ms)

# ============================================
# SERVER CONFIGURATION
# ============================================

# HTTP Server Port
server.port=9810
# - Port for REST API endpoints
# - Default: 8080
# - Change to avoid conflicts

# ============================================
# LOGGING CONFIGURATION
# ============================================

# Kafka Logging Level
logging.level.org.apache.kafka=INFO
# Levels: TRACE, DEBUG, INFO, WARN, ERROR
# - INFO: Standard operational messages
# - DEBUG: Detailed debugging (very verbose)

# Spring Kafka Logging Level
logging.level.org.springframework.kafka=INFO
# - Logs Spring Kafka framework messages

# Application Logging Level
logging.level.expensetracker.Userservice=INFO
# - Your application logs
# - Change to DEBUG for detailed app logs
```

### Environment Variables

**Docker Compose / Production:**

```yaml
environment:
  - KAFKA_HOST=kafka-broker
  - KAFKA_PORT=9092
  - MYSQL_HOST=mysql-server
  - MYSQL_PORT=3306
  - MYSQL_DB=userservice
  - SPRING_DATASOURCE_USERNAME=appuser
  - SPRING_DATASOURCE_PASSWORD=${DB_PASSWORD}  # From secrets
```

**Application Property Resolution:**

```
1. Check environment variable: KAFKA_HOST
   → Found: "kafka-broker"
   → Use it

2. If not found: Use default value "localhost"

Result: spring.kafka.bootstrap-servers = "kafka-broker:9092"
```

---

## Error Handling & Troubleshooting

### Common Issues

#### Issue 1: @EnableKafka Missing

**Symptom:**
```
- Application starts successfully
- No errors in logs
- @KafkaListener never called
- Messages stay in Kafka queue
```

**Diagnosis:**
```
1. Check @EnableKafka on main application class:
   
   @SpringBootApplication
   @EnableKafka  // ← This is REQUIRED!
   public class UserserviceApplication { ... }

2. If missing, Spring Boot won't scan for @KafkaListener
```

**Solution:**
```java
Add @EnableKafka annotation
```

**Console indicates missing @EnableKafka:**
```
// You won't see these messages:
INFO  partitions assigned: [user_service-0]
INFO  Setting offset for partition...
```

---

#### Issue 2: Deserialization Failure

**Symptom:**
```
- Consumer receives messages
- Deserializer throws exception
- Listener method never called
- Messages redelivered infinitely
```

**Diagnosis:**
```
Console shows:
ERROR Failed to deserialize message from topic user_service: {...}
com.fasterxml.jackson.databind.exc.UnrecognizedPropertyException: 
  Unrecognized field "user_id"
```

**Common Causes:**

1. **Missing SNAKE_CASE strategy:**
```java
// WRONG:
objectMapper = new ObjectMapper();
// No naming strategy set

// CORRECT:
objectMapper.setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE);
```

2. **Mismatched field names:**
```java
// JSON has: "user_id"
// DTO has: private String id;  // ← Wrong field name!

// CORRECT:
@JsonProperty("user_id")
private String userId;
```

3. **Missing @JsonProperty annotations:**
```java
// If JSON uses snake_case but annotations missing:
private String userId;  // Won't match "user_id" without annotation
```

**Solution:**
```java
public UserInfoDeserializer() {
    this.objectMapper = new ObjectMapper();
    this.objectMapper.setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE);
    this.objectMapper.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
    this.objectMapper.findAndRegisterModules();
}
```

---

#### Issue 3: Topic Name Mismatch

**Symptom:**
```
- Application starts
- Consumer connects to Kafka
- No messages received
- Messages in different topic
```

**Diagnosis:**
```
1. Check application.properties:
   spring.kafka.topic-json.name=user_service

2. Check producer (AuthService) sends to:
   kafkaTemplate.send("user_service", message);

3. Verify with Kafka console:
   docker exec -it kafka kafka-topics --list --bootstrap-server localhost:9092
   
   Output:
   user_service  ← Must exist
```

**Solution:**
```
Ensure consistent topic names:
- Producer: "user_service"
- Consumer: "user_service"
- Property: spring.kafka.topic-json.name=user_service
```

---

#### Issue 4: Database Connection Failure

**Symptom:**
```
Application fails to start:
ERROR Failed to configure a DataSource: 'url' attribute is not specified
```

**Diagnosis:**
```
1. Check application.properties:
   spring.datasource.url=jdbc:mysql://localhost:3306/userservice

2. Verify MySQL is running:
   docker ps | grep mysql
   
3. Test connection:
   mysql -h localhost -P 3306 -u root -p
```

**Common Causes:**

1. **MySQL not running:**
```bash
docker-compose up -d mysql
```

2. **Wrong credentials:**
```properties
spring.datasource.username=root
spring.datasource.password=wrongpassword  ← Check this!
```

3. **Database doesn't exist:**
```sql
CREATE DATABASE userservice;
```

**Solution:**
```
1. Start MySQL
2. Create database
3. Verify credentials
4. Test connection manually
```

---

#### Issue 5: Consumer Group Offset Issues

**Symptom:**
```
- Old messages not processed
- Consumer starts from wrong position
```

**Diagnosis:**
```
1. Check consumer group offsets:
   docker exec -it kafka kafka-consumer-groups \
     --bootstrap-server localhost:9092 \
     --group userinfo-consumer-group \
     --describe

   Output:
   TOPIC           PARTITION  CURRENT-OFFSET  LOG-END-OFFSET  LAG
   user_service    0          100             150             50
                              ↑               ↑               ↑
                         Last committed   Latest message   Unprocessed
```

**Reset Offsets (if needed):**
```bash
# Reset to earliest:
docker exec -it kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --group userinfo-consumer-group \
  --topic user_service \
  --reset-offsets --to-earliest \
  --execute

# Reset to specific offset:
docker exec -it kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --group userinfo-consumer-group \
  --topic user_service \
  --reset-offsets --to-offset 50 \
  --execute
```

**Solution:**
```properties
# For development (always start from beginning):
spring.kafka.consumer.auto-offset-reset=earliest

# For production (only new messages):
spring.kafka.consumer.auto-offset-reset=latest
```

---

### Debugging Tips

#### Enable Debug Logging

```properties
# Detailed Kafka logs
logging.level.org.apache.kafka=DEBUG
logging.level.org.springframework.kafka=DEBUG

# Application logs
logging.level.expensetracker.Userservice=DEBUG

# SQL logs with parameters
logging.level.org.hibernate.SQL=DEBUG
logging.level.org.hibernate.type.descriptor.sql.BasicBinder=TRACE
```

**Output with TRACE:**
```
Hibernate: select ... from users where user_id=?
TRACE o.h.type.descriptor.sql.BasicBinder - binding parameter [1] as [VARCHAR] - [auth0|123456]
```

---

#### Add Logging to Components

**Consumer:**
```java
@KafkaListener(...)
public void listen(@Payload UserInfoDto eventData) {
    log.debug("Received message: {}", eventData);
    log.debug("Topic: {}, Partition: {}, Offset: {}", topic, partition, offset);
    
    // Processing...
    
    log.debug("Processing completed for user: {}", eventData.getUserId());
}
```

**Deserializer:**
```java
public UserInfoDto deserialize(String topic, byte[] data) {
    String json = new String(data, StandardCharsets.UTF_8);
    log.debug("Deserializing from {}: {}", topic, json);
    
    UserInfoDto dto = objectMapper.readValue(data, UserInfoDto.class);
    
    log.debug("Deserialized to: {}", dto);
    return dto;
}
```

**Service:**
```java
public UserInfoDto createOrUpdateUser(UserInfoDto dto) {
    log.debug("Processing user: {}", dto.getUserId());
    
    Optional<UserInfo> existing = userRepository.findByUserId(dto.getUserId());
    log.debug("User exists: {}", existing.isPresent());
    
    // Processing...
    
    log.debug("User saved: {}", result.getUserId());
    return result;
}
```

---

#### Kafka Console Consumer (Manual Testing)

**Consume messages manually:**
```bash
docker exec -it kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic user_service \
  --from-beginning \
  --property print.key=true \
  --property print.timestamp=true
```

**Output:**
```
CreateTime:1706789123456    null    {"user_id":"auth0|123456","first_name":"John",...}
```

---

#### Database Verification

**Check if data saved:**
```sql
-- Connect to MySQL
docker exec -it mysql mysql -u root -p userservice

-- View users table
SELECT * FROM users;

-- Check specific user
SELECT * FROM users WHERE user_id = 'auth0|123456';

-- Count total users
SELECT COUNT(*) FROM users;
```

---

## Best Practices

### 1. Configuration Management

**Don't hardcode credentials:**

```properties
# BAD:
spring.datasource.password=mypassword123

# GOOD:
spring.datasource.password=${DB_PASSWORD}
```

**Use profiles:**

```properties
# application-dev.properties
spring.kafka.bootstrap-servers=localhost:9092
spring.datasource.url=jdbc:mysql://localhost:3306/userservice

# application-prod.properties
spring.kafka.bootstrap-servers=kafka-cluster:9092
spring.datasource.url=jdbc:mysql://db-cluster:3306/userservice
```

**Run with profile:**
```bash
java -jar userservice.jar --spring.profiles.active=prod
```

---

### 2. Error Handling

**Consumer error handling:**

```java
@KafkaListener(...)
public void listen(@Payload UserInfoDto eventData) {
    try {
        userService.createOrUpdateUser(eventData);
    } catch (DataIntegrityViolationException e) {
        // Duplicate key, constraint violation
        log.error("Data integrity error for user {}: {}", 
                 eventData.getUserId(), e.getMessage());
        // Don't re-throw - message is invalid, skip it
        
    } catch (Exception e) {
        // Unexpected error
        log.error("Unexpected error processing user {}", 
                 eventData.getUserId(), e);
        // Re-throw to trigger retry
        throw e;
    }
}
```

**Dead Letter Queue (advanced):**

```java
@Bean
public CommonErrorHandler errorHandler() {
    DefaultErrorHandler handler = new DefaultErrorHandler(
        new DeadLetterPublishingRecoverer(kafkaTemplate),
        new FixedBackOff(1000L, 3)  // Retry 3 times with 1s delay
    );
    return handler;
}
```

---

### 3. Performance Optimization

**Batch processing (if appropriate):**

```java
@KafkaListener(
    topics = "user_service",
    containerFactory = "batchListenerContainerFactory"
)
public void listenBatch(List<UserInfoDto> users) {
    // Process multiple messages at once
    userService.createOrUpdateUsers(users);
}
```

**Connection pool tuning:**

```properties
# Formula: connections = (core_count * 2) + effective_spindle_count
# For 4 cores + HDD: (4 * 2) + 1 = 9
# Round up to: 10-20

spring.datasource.hikari.maximum-pool-size=20
spring.datasource.hikari.minimum-idle=10
```

**Kafka consumer tuning:**

```properties
# Increase if processing is slow
spring.kafka.consumer.properties.max.poll.interval.ms=600000  # 10 minutes

# Fetch more messages per poll (if fast processing)
spring.kafka.consumer.properties.max.poll.records=500

# Larger fetch sizes
spring.kafka.consumer.properties.fetch.min.bytes=50000
```

---

### 4. Monitoring

**Actuator endpoints:**

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
```

```properties
management.endpoints.web.exposure.include=health,metrics,info
management.endpoint.health.show-details=always
```

**Access:**
```
http://localhost:9810/actuator/health
http://localhost:9810/actuator/metrics
```

**Metrics to monitor:**

```
- kafka.consumer.fetch-manager.records-consumed-total
- kafka.consumer.fetch-manager.records-lag-max
- hikaricp.connections.active
- hikaricp.connections.idle
- jvm.memory.used
```

---

### 5. Testing

**Unit test service:**

```java
@ExtendWith(MockitoExtension.class)
class UserServiceTest {
    
    @Mock
    private UserRepository userRepository;
    
    @InjectMocks
    private UserService userService;
    
    @Test
    void createOrUpdateUser_NewUser_InsertsUser() {
        // Arrange
        UserInfoDto dto = new UserInfoDto("123", "John", "Doe", ...);
        when(userRepository.findByUserId("123")).thenReturn(Optional.empty());
        when(userRepository.save(any())).thenReturn(new UserInfo(...));
        
        // Act
        UserInfoDto result = userService.createOrUpdateUser(dto);
        
        // Assert
        assertNotNull(result);
        verify(userRepository).save(any());
    }
}
```

**Integration test consumer:**

```java
@SpringBootTest
@EmbeddedKafka(topics = "user_service")
class AuthServiceConsumerIntegrationTest {
    
    @Autowired
    private KafkaTemplate<String, UserInfoDto> kafkaTemplate;
    
    @Autowired
    private UserRepository userRepository;
    
    @Test
    void listen_ValidMessage_SavesUser() throws Exception {
        // Arrange
        UserInfoDto dto = new UserInfoDto("123", "John", "Doe", ...);
        
        // Act
        kafkaTemplate.send("user_service", dto).get();
        
        // Wait for async processing
        Thread.sleep(3000);
        
        // Assert
        Optional<UserInfo> saved = userRepository.findByUserId("123");
        assertTrue(saved.isPresent());
        assertEquals("John", saved.get().getFirstName());
    }
}
```

---

### 6. Schema Evolution

**Database migrations (Flyway):**

```xml
<dependency>
    <groupId>org.flywaydb</groupId>
    <artifactId>flyway-core</artifactId>
</dependency>
```

**Migration file:** `src/main/resources/db/migration/V1__create_users_table.sql`

```sql
CREATE TABLE users (
    user_id VARCHAR(255) PRIMARY KEY,
    first_name VARCHAR(255) NOT NULL,
    last_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone_number BIGINT NOT NULL,
    profile_pic VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE INDEX idx_email ON users(email);
```

**V2__add_user_fields.sql:**

```sql
ALTER TABLE users ADD COLUMN status VARCHAR(20) DEFAULT 'ACTIVE';
ALTER TABLE users ADD COLUMN last_login TIMESTAMP NULL;
```

---

## Appendix

### Complete File Listings

See individual component sections for complete code.

### Kafka Commands Reference

```bash
# List topics
kafka-topics --list --bootstrap-server localhost:9092

# Describe topic
kafka-topics --describe --topic user_service --bootstrap-server localhost:9092

# Create topic
kafka-topics --create --topic user_service --partitions 3 --replication-factor 1 --bootstrap-server localhost:9092

# Delete topic
kafka-topics --delete --topic user_service --bootstrap-server localhost:9092

# List consumer groups
kafka-consumer-groups --list --bootstrap-server localhost:9092

# Describe consumer group
kafka-consumer-groups --describe --group userinfo-consumer-group --bootstrap-server localhost:9092

# Reset offsets
kafka-consumer-groups --bootstrap-server localhost:9092 \
  --group userinfo-consumer-group \
  --topic user_service \
  --reset-offsets --to-earliest \
  --execute

# Produce message manually
kafka-console-producer --topic user_service --bootstrap-server localhost:9092
> {"user_id":"test123","first_name":"Test",...}

# Consume messages
kafka-console-consumer --topic user_service --from-beginning --bootstrap-server localhost:9092
```

### MySQL Commands Reference

```sql
-- Create database
CREATE DATABASE userservice CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Show tables
SHOW TABLES;

-- Describe table structure
DESCRIBE users;

-- View all users
SELECT * FROM users;

-- Count users
SELECT COUNT(*) FROM users;

-- Find user by email
SELECT * FROM users WHERE email = 'john@example.com';

-- Delete user
DELETE FROM users WHERE user_id = 'auth0|123456';

-- Truncate table (delete all data)
TRUNCATE TABLE users;

-- Show indexes
SHOW INDEX FROM users;

-- Create index
CREATE INDEX idx_email ON users(email);
```

---

## Summary

This UserService application demonstrates:

1. **Event-Driven Architecture** - Consumes messages from Kafka
2. **Spring Boot Auto-Configuration** - Minimal configuration, maximum functionality
3. **JPA/Hibernate ORM** - Object-relational mapping with automatic SQL generation
4. **Connection Pooling** - Efficient database connection management
5. **Custom Serialization** - Flexible JSON handling with Jackson
6. **Repository Pattern** - Clean separation of data access
7. **Service Layer** - Business logic isolation
8. **Error Handling** - Robust exception management
9. **Scalability** - Can add more consumers to the same group for load balancing

**Key Takeaways:**

- `@EnableKafka` is CRITICAL for Kafka listener detection
- Custom deserializers must handle naming strategies properly
- JPA persistence context provides automatic change tracking
- Connection pooling improves performance significantly
- Consumer groups enable parallel processing and fault tolerance

---

**Document Version:** 1.0  
**Last Updated:** 2024-02-05  
**Application:** UserService (Expense Tracker Microservices)
