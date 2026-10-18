# 🎯 SPRING BOOT FRAMEWORK RULES & TEMPLATES

## 📋 **PART 1: WHAT MUST BE EXACT FOR SPRING TO WORK**

Spring Boot uses **naming conventions**, **annotations**, and **interfaces** to automatically wire everything together.

---

## 🔴 **MANDATORY FRAMEWORK REQUIREMENTS**

### **1. MAIN APPLICATION CLASS**

**✅ MUST HAVE:**
```java
@SpringBootApplication  // ← REQUIRED annotation
public class App {      // ← Name can be ANYTHING (App, Application, AuthServiceApplication)
    
    public static void main(String[] args) {  // ← MUST be exactly this signature
        SpringApplication.run(App.class, args);  // ← REQUIRED method
    }
}
```

**❌ CANNOT:**
- Remove `@SpringBootApplication`
- Change `main` method signature
- Remove `SpringApplication.run()`

**✅ CAN:**
- Name the class anything: `App`, `AuthService`, `MyApplication`
- Add additional methods

---

### **2. CONTROLLERS - URL MAPPING**

**✅ FRAMEWORK REQUIREMENTS:**
```java
@RestController  // ← REQUIRED: Tells Spring this is a REST controller
// OR
@Controller      // ← REQUIRED: Tells Spring this is a controller

public class AuthController {  // ← Name can be ANYTHING
    
    @PostMapping("auth/v1/signup")  // ← Method name can be ANYTHING
    public ResponseEntity signup(@RequestBody UserInfoDto dto) {
        // Your logic
    }
}
```

**🔴 MANDATORY:**
1. **Class-level annotation:** `@RestController` or `@Controller`
2. **Method-level annotation:** `@PostMapping`, `@GetMapping`, `@PutMapping`, `@DeleteMapping`, `@RequestMapping`
3. **Parameter annotation:** `@RequestBody`, `@PathVariable`, `@RequestParam` (if needed)

**🟢 YOUR CHOICE:**
1. **Class name:** `AuthController`, `UserController`, `MyController`, `XYZ` (anything!)
2. **Method name:** `signup()`, `createUser()`, `register()`, `doSignup()` (anything!)
3. **Package name:** `controller`, `controllers`, `api`, `web` (anything!)

**Example - All Valid:**
```java
// Option 1
@RestController
public class AuthController {
    @PostMapping("/signup")
    public ResponseEntity signup(...) { }
}

// Option 2
@RestController
public class UserRegistrationAPI {
    @PostMapping("/register")
    public ResponseEntity createNewUser(...) { }
}

// Option 3
@Controller
public class XYZ {
    @PostMapping("/auth/create")
    public ResponseEntity doSomething(...) { }
}
```

---

### **3. SERVICES - BUSINESS LOGIC**

**✅ FRAMEWORK REQUIREMENTS:**
```java
@Service  // ← REQUIRED: Tells Spring this is a service bean
// OR
@Component  // ← Alternative: Generic Spring component

public class JwtService {  // ← Name can be ANYTHING
    
    public String generateToken(String username) {  // ← Method name can be ANYTHING
        // Your logic
    }
}
```

**🔴 MANDATORY:**
1. **Class-level annotation:** `@Service` or `@Component`

**🟢 YOUR CHOICE:**
1. **Class name:** `JwtService`, `TokenService`, `AuthService`, `MyService`
2. **Method names:** `generateToken()`, `createToken()`, `makeJWT()`, `doToken()`
3. **Package name:** `service`, `services`, `business`, `logic`

---

### **4. REPOSITORIES - DATABASE ACCESS**

**✅ FRAMEWORK REQUIREMENTS:**
```java
@Repository  // ← REQUIRED: Tells Spring this is a repository
public interface UserRepository extends CrudRepository<UserInfo, String> {
    //                                    ↑ REQUIRED: Extend CrudRepository or JpaRepository
    //                                    Entity type ↑      ↑ ID type
    
    // 🔴 NAMING CONVENTION MATTERS HERE!
    UserInfo findByUsername(String username);  // ← Method NAME creates the query!
}
```

**🔴 MANDATORY:**
1. **Must be an interface** (not a class)
2. **Must extend:** `CrudRepository<Entity, IdType>` or `JpaRepository<Entity, IdType>`
3. **Annotation:** `@Repository`
4. **Method naming follows pattern:** `findBy`, `deleteBy`, `countBy`, etc.

**🟢 YOUR CHOICE:**
1. **Interface name:** `UserRepository`, `UserRepo`, `UserDAO`, `UserDatabase`
2. **Package name:** `repository`, `repositories`, `dao`, `data`

**🔥 SPECIAL: Query Derivation - Method Names Matter!**

Spring Data JPA generates queries based on **method names**:

```java
// ✅ VALID - Spring understands these patterns:
UserInfo findByUsername(String username);
// → SELECT * FROM users WHERE username = ?

UserInfo findByEmail(String email);
// → SELECT * FROM users WHERE email = ?

List<UserInfo> findByUsernameAndEmail(String username, String email);
// → SELECT * FROM users WHERE username = ? AND email = ?

List<UserInfo> findByAgeGreaterThan(int age);
// → SELECT * FROM users WHERE age > ?

Long countByUsername(String username);
// → SELECT COUNT(*) FROM users WHERE username = ?

void deleteByUsername(String username);
// → DELETE FROM users WHERE username = ?

// ❌ INVALID - Spring won't understand:
UserInfo getUser(String username);  // Must start with find/get/read/query/stream
UserInfo findUser(String username);  // Missing "By"
```

**Pattern:**
```
[findBy|getBy|readBy|queryBy|streamBy|countBy|deleteBy] + [FieldName] + [Condition]
```

---

### **5. ENTITIES - DATABASE MODELS**

**✅ FRAMEWORK REQUIREMENTS:**
```java
@Entity  // ← REQUIRED: Tells JPA this is a database entity
@Table(name = "users")  // ← OPTIONAL: Table name (defaults to class name lowercase)
public class UserInfo {  // ← Class name can be ANYTHING
    
    @Id  // ← REQUIRED: Marks primary key
    @GeneratedValue(strategy = GenerationType.IDENTITY)  // ← OPTIONAL: Auto-generate ID
    private String userId;
    
    private String username;  // ← Field names become column names (auto snake_case)
    private String password;
}
```

**🔴 MANDATORY:**
1. **Class annotation:** `@Entity`
2. **Primary key field:** Must have `@Id`
3. **Package name:** Must be scanned by `@SpringBootApplication` (same package or sub-package)

**🟢 YOUR CHOICE:**
1. **Class name:** `UserInfo`, `User`, `UserEntity`, `AppUser`
2. **Field names:** `username`, `userName`, `user_name` (JPA handles conversions)
3. **Table name:** Default is class name lowercase, or specify with `@Table(name = "...")`

**Field → Column Mapping:**
```java
private String userName;  
// → Column name: user_name (auto converts to snake_case with Hibernate naming strategy)

@Column(name = "user_name")  // ← Explicit name
private String userName;
// → Column name: user_name (explicit)
```

---

### **6. SECURITY CONFIG - MUST IMPLEMENT PATTERN**

**✅ FRAMEWORK REQUIREMENTS:**
```java
@Configuration  // ← REQUIRED: Marks this as config class
@EnableMethodSecurity  // ← REQUIRED: Enables @PreAuthorize, @Secured
public class SecurityConfig {  // ← Name can be ANYTHING
    
    @Bean  // ← REQUIRED: Tells Spring to manage this as a bean
    public PasswordEncoder passwordEncoder() {  // ← Method name can be ANYTHING
        return new BCryptPasswordEncoder();
    }
    
    @Bean  // ← REQUIRED
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
        //                                          ↑ Parameter name can be anything
        return http
            .csrf(AbstractHttpConfigurer::disable)
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/auth/v1/login").permitAll()
                .anyRequest().authenticated()
            )
            .build();
    }
    
    @Bean  // ← REQUIRED
    public AuthenticationManager authenticationManager(
        AuthenticationConfiguration config  // ← Parameter name can be anything
    ) throws Exception {
        return config.getAuthenticationManager();
    }
}
```

**🔴 MANDATORY:**
1. **Class annotation:** `@Configuration`
2. **Method annotation:** `@Bean` for each bean you want Spring to manage
3. **Method return types:** Must return the correct type (`PasswordEncoder`, `SecurityFilterChain`, etc.)

**🟢 YOUR CHOICE:**
1. **Class name:** `SecurityConfig`, `WebSecurityConfig`, `AppSecurity`
2. **Method names:** `passwordEncoder()`, `getPasswordEncoder()`, `encoder()`
3. **Package name:** `config`, `configuration`, `security`

---

### **7. FILTERS - MUST EXTEND PATTERN**

**✅ FRAMEWORK REQUIREMENTS:**
```java
@Component  // ← REQUIRED: Makes it a Spring bean
public class JwtAuthFilter extends OncePerRequestFilter {  // ← MUST extend this
    //                              ↑ REQUIRED base class
    
    @Autowired  // ← REQUIRED for dependencies
    private JwtService jwtService;
    
    @Override  // ← REQUIRED: Must override this exact method
    protected void doFilterInternal(
        HttpServletRequest request,   // ← EXACT parameter types required
        HttpServletResponse response,
        FilterChain filterChain
    ) throws ServletException, IOException {
        
        // Your logic
        
        filterChain.doFilter(request, response);  // ← REQUIRED: Must call this
    }
}
```

**🔴 MANDATORY:**
1. **Must extend:** `OncePerRequestFilter` (or `GenericFilterBean`, `Filter`)
2. **Must override:** `doFilterInternal()` with exact signature
3. **Must call:** `filterChain.doFilter(request, response)` to continue chain
4. **Annotation:** `@Component`

**🟢 YOUR CHOICE:**
1. **Class name:** `JwtAuthFilter`, `JwtFilter`, `TokenFilter`, `AuthFilter`
2. **Package name:** `filter`, `filters`, `security`, `auth`

---

### **8. USER DETAILS SERVICE - MUST IMPLEMENT INTERFACE**

**✅ FRAMEWORK REQUIREMENTS:**
```java
@Component  // ← REQUIRED: Or @Service
public class UserDetailServiceImpl implements UserDetailsService {
    //                                         ↑ REQUIRED interface
    
    @Override  // ← REQUIRED: Must override this exact method
    public UserDetails loadUserByUsername(String username) 
        throws UsernameNotFoundException {
        //     ↑ Method name MUST be exactly this
        //     ↑ Return type MUST be UserDetails
        //     ↑ Parameter MUST be String
        
        // Your logic
        return new CustomUserDetails(user);
    }
}
```

**🔴 MANDATORY:**
1. **Must implement:** `UserDetailsService` interface
2. **Must override:** `loadUserByUsername(String username)`
3. **Must return:** `UserDetails` type (or throw `UsernameNotFoundException`)

**🟢 YOUR CHOICE:**
1. **Class name:** `UserDetailServiceImpl`, `CustomUserDetailsService`, `MyUserService`
2. **Package name:** `service`, `security`, `auth`

---

### **9. USER DETAILS - MUST IMPLEMENT INTERFACE**

**✅ FRAMEWORK REQUIREMENTS:**
```java
public class CustomUserDetails implements UserDetails {
    //                                    ↑ REQUIRED interface
    
    // 🔴 MUST implement ALL these methods:
    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return authorities;  // Must return Collection<GrantedAuthority>
    }
    
    @Override
    public String getPassword() {
        return password;
    }
    
    @Override
    public String getUsername() {
        return username;
    }
    
    @Override
    public boolean isAccountNonExpired() {
        return true;
    }
    
    @Override
    public boolean isAccountNonLocked() {
        return true;
    }
    
    @Override
    public boolean isCredentialsNonExpired() {
        return true;
    }
    
    @Override
    public boolean isEnabled() {
        return true;
    }
}
```

**🔴 MANDATORY:**
1. **Must implement:** `UserDetails` interface
2. **Must override:** All 7 methods with exact signatures
3. **getAuthorities()** must return `Collection<? extends GrantedAuthority>`

**🟢 YOUR CHOICE:**
1. **Class name:** `CustomUserDetails`, `AppUserDetails`, `MyUser`

---

### **10. DTOs - NO REQUIREMENTS!**

**✅ COMPLETELY YOUR CHOICE:**
```java
// Option 1: Plain class
public class UserInfoDto {
    private String username;
    private String password;
}

// Option 2: With Lombok
@Data
public class AuthRequestDTO {
    private String username;
    private String password;
}

// Option 3: With validation
@Data
public class SignupRequest {
    @NotBlank
    private String username;
    
    @Size(min = 8)
    private String password;
}
```

**🟢 YOUR CHOICE:**
1. **Class name:** Anything
2. **Field names:** Anything
3. **Annotations:** Optional (Lombok, validation, Jackson)

---

## 📊 **QUICK REFERENCE: WHAT'S REQUIRED VS OPTIONAL**

| Component | Required Annotation | Required Extends/Implements | Method Names Matter? |
|-----------|--------------------|-----------------------------|----------------------|
| **Main Class** | `@SpringBootApplication` | No | `main()` must be exact |
| **Controller** | `@RestController` or `@Controller` | No | ❌ No (your choice) |
| **Service** | `@Service` or `@Component` | No | ❌ No (your choice) |
| **Repository** | `@Repository` | `CrudRepository` or `JpaRepository` | ✅ YES! (`findBy`, `deleteBy`) |
| **Entity** | `@Entity` | No | ❌ No (field names) |
| **Config** | `@Configuration` | No | ❌ No (your choice) |
| **Filter** | `@Component` | `OncePerRequestFilter` | ✅ `doFilterInternal()` exact |
| **UserDetailsService** | `@Component` or `@Service` | `UserDetailsService` | ✅ `loadUserByUsername()` exact |
| **UserDetails** | No | `UserDetails` | ✅ All 7 methods exact |
| **DTO** | Optional | No | ❌ No requirements |

---

## 🎯 **COMPLETE TEMPLATE - COPY & PASTE**

### **Template 1: Minimal Auth Service**

```
src/main/java/com/yourcompany/auth/
├── AuthApplication.java                    // Main class
├── controller/
│   ├── AuthController.java                // Signup, Login
│   └── TokenController.java               // Refresh token
├── service/
│   ├── JwtService.java                    // JWT generation/validation
│   ├── RefreshTokenService.java           // Refresh token logic
│   └── UserDetailServiceImpl.java         // Load users (MUST implement UserDetailsService)
├── repository/
│   ├── UserRepository.java                // Database access (MUST extend CrudRepository)
│   └── RefreshTokenRepository.java
├── entity/
│   ├── UserInfo.java                      // Database model (MUST have @Entity)
│   └── RefreshToken.java
├── security/
│   ├── SecurityConfig.java                // Security config (MUST have @Configuration)
│   ├── JwtAuthFilter.java                 // JWT filter (MUST extend OncePerRequestFilter)
│   └── CustomUserDetails.java             // UserDetails wrapper (MUST implement UserDetails)
└── dto/
    ├── AuthRequestDTO.java                // Login request
    ├── UserInfoDto.java                   // Signup request
    └── JwtResponseDTO.java                // Token response

src/main/resources/
└── application.properties                  // Configuration file
```

---

### **Template 2: Files You MUST Create**

**1. Main Application:**
```java
package com.yourcompany.auth;

@SpringBootApplication  // REQUIRED
public class AuthApplication {
    public static void main(String[] args) {  // REQUIRED EXACT
        SpringApplication.run(AuthApplication.class, args);  // REQUIRED
    }
}
```

**2. Security Config:**
```java
@Configuration  // REQUIRED
@EnableMethodSecurity  // REQUIRED for @PreAuthorize
public class SecurityConfig {
    
    @Bean  // REQUIRED
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }
    
    @Bean  // REQUIRED
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
        return http
            .csrf(AbstractHttpConfigurer::disable)
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/auth/v1/login", "/auth/v1/signup").permitAll()
                .anyRequest().authenticated()
            )
            .build();
    }
    
    @Bean  // REQUIRED
    public AuthenticationManager authenticationManager(
        AuthenticationConfiguration config
    ) throws Exception {
        return config.getAuthenticationManager();
    }
}
```

**3. UserDetailsService Implementation:**
```java
@Component  // REQUIRED
public class UserDetailServiceImpl implements UserDetailsService {  // REQUIRED interface
    
    @Override  // REQUIRED
    public UserDetails loadUserByUsername(String username) 
        throws UsernameNotFoundException {  // EXACT signature required
        
        // Your database query
        UserInfo user = userRepository.findByUsername(username);
        
        if (user == null) {
            throw new UsernameNotFoundException("User not found");
        }
        
        return new CustomUserDetails(user);  // MUST return UserDetails
    }
}
```

**4. CustomUserDetails:**
```java
public class CustomUserDetails implements UserDetails {  // REQUIRED interface
    
    private String username;
    private String password;
    private Collection<? extends GrantedAuthority> authorities;
    
    // Constructor
    public CustomUserDetails(UserInfo user) {
        this.username = user.getUsername();
        this.password = user.getPassword();
        this.authorities = convertRoles(user.getRoles());
    }
    
    // REQUIRED: ALL 7 methods with EXACT signatures
    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return authorities;
    }
    
    @Override
    public String getPassword() { return password; }
    
    @Override
    public String getUsername() { return username; }
    
    @Override
    public boolean isAccountNonExpired() { return true; }
    
    @Override
    public boolean isAccountNonLocked() { return true; }
    
    @Override
    public boolean isCredentialsNonExpired() { return true; }
    
    @Override
    public boolean isEnabled() { return true; }
}
```

**5. JWT Filter:**
```java
@Component  // REQUIRED
public class JwtAuthFilter extends OncePerRequestFilter {  // REQUIRED base class
    
    @Autowired
    private JwtService jwtService;
    
    @Override  // REQUIRED
    protected void doFilterInternal(  // EXACT method signature required
        HttpServletRequest request, 
        HttpServletResponse response, 
        FilterChain filterChain
    ) throws ServletException, IOException {
        
        String authHeader = request.getHeader("Authorization");
        
        if (authHeader != null && authHeader.startsWith("Bearer ")) {
            String token = authHeader.substring(7);
            String username = jwtService.extractUsername(token);
            
            if (username != null) {
                UserDetails userDetails = userDetailsService.loadUserByUsername(username);
                
                if (jwtService.validateToken(token, userDetails)) {
                    UsernamePasswordAuthenticationToken authToken = 
                        new UsernamePasswordAuthenticationToken(
                            userDetails, null, userDetails.getAuthorities()
                        );
                    SecurityContextHolder.getContext().setAuthentication(authToken);
                }
            }
        }
        
        filterChain.doFilter(request, response);  // REQUIRED
    }
}
```

**6. Repository:**
```java
@Repository  // REQUIRED
public interface UserRepository extends CrudRepository<UserInfo, String> {
    //                                  REQUIRED extend ↑      ↑ Entity  ↑ ID type
    
    // Method names follow naming convention
    UserInfo findByUsername(String username);  // findBy + FieldName
}
```

**7. Entity:**
```java
@Entity  // REQUIRED
@Table(name = "users")  // Optional
public class UserInfo {
    
    @Id  // REQUIRED
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private String userId;
    
    private String username;
    private String password;
}
```

**8. Controller:**
```java
@RestController  // REQUIRED
public class AuthController {
    
    @Autowired  // REQUIRED for DI
    private UserDetailServiceImpl userService;
    
    @PostMapping("/auth/v1/signup")  // REQUIRED
    public ResponseEntity signup(@RequestBody UserInfoDto dto) {
        // Your logic
    }
}
```

---

## 🧠 **PART 2: MEMORY TRICKS**

### **Trick 1: The "SCREED" Pattern**

Every Spring Boot app has these layers (like MERN has MVC):

**S** - **S**ervice (Business logic - `@Service`)  
**C** - **C**ontroller (HTTP endpoints - `@RestController`)  
**R** - **R**epository (Database - `@Repository`, extends `CrudRepository`)  
**E** - **E**ntity (Database model - `@Entity`, `@Id`)  
**E** - **E**ntry point (Main class - `@SpringBootApplication`)  
**D** - **D**TO (Data transfer - no annotations needed)  

```
Request → Controller → Service → Repository → Entity (Database)
           ↓                                      ↑
          DTO ←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←←
```

---

### **Trick 2: Annotation Rhyme**

```
@RestController makes routes appear,
@Service keeps business logic clear,
@Repository talks to database,
@Entity is the table's face,
@Component for generic beans,
@Configuration for app's scenes,
@Autowired brings dependencies near,
@Bean creates objects Spring can steer!
```

---

### **Trick 3: The "3 Musts for Security"**

**M**ust implement `UserDetailsService`  
**M**ust implement `UserDetails`  
**M**ust extend `OncePerRequestFilter`  

If you have these 3, Spring Security works!

---

### **Trick 4: Repository Method Naming Formula**

```
[Action] + By + [Field] + [Condition]
   ↓       ↓      ↓          ↓
 find    By   Username    (none)

Examples:
- findByUsername
- deleteByEmail
- countByAgeGreaterThan
- existsByUsernameAndEmail
```

**Actions:** find, get, read, query, stream, count, delete, exists  
**By:** Always "By"  
**Field:** Your entity field name (camelCase)  
**Condition:** And, Or, GreaterThan, LessThan, Like, etc.

---

### **Trick 5: Bean Creation Pattern**

```
@Configuration class {
    
    @Bean
    public [Type] methodName() {
        return new [Implementation]();
    }
}

Examples:
@Bean
public PasswordEncoder passwordEncoder() {
    return new BCryptPasswordEncoder();
}
```

**Remember:** Method name = bean name, Return type matters!

---

### **Trick 6: Filter Pattern - "DOPE"**

**D**eclare `@Component`  
**O**verride `doFilterInternal`  
**P**rocess request/response  
**E**xit with `filterChain.doFilter()`  

---

### **Trick 7: The Dependency Injection Mantra**

```
"If Spring creates it, I can @Autowire it!"

What Spring creates:
- @Component, @Service, @Repository, @Controller classes
- @Bean methods
- Anything with a Spring annotation
```

---

### **Trick 8: Entity Field → Database Column**

```
Java Field:      username
Database Column: username (same)

Java Field:      userName
Database Column: user_name (snake_case by default)

Override:
@Column(name = "custom_name")
private String userName;
```

---

## 📝 **PART 3: ROTATING REFRESH TOKEN (YOUTUBE STYLE)**

### **Current Behavior:**
```
Login → Get both tokens
Use refresh token → Get NEW access token + SAME refresh token
```

### **YouTube Style (Rotating Refresh Token):**
```
Login → Get both tokens
Use refresh token → Get NEW access token + NEW refresh token (old one invalidated)

If 30 days of inactivity → Both tokens expire → Must login again
```

---

### **Implementation:**

**📁 FILE: `RefreshTokenService.java`**

```java
@Service
public class RefreshTokenService {

    private final RefreshTokenRepository refreshTokenRepository;
    private final UserRepository userRepository;

    @Value("${REFRESH_TOKEN_EXPIRY}")
    private Long refreshTokenExpiry;  // 30 days

    // Modified: Create AND rotate refresh token
    public RefreshToken createRefreshToken(String username) {
        UserInfo user = userRepository.findByUsername(username);
        
        // CHANGE 1: Delete old refresh tokens for this user
        refreshTokenRepository.deleteByUserInfo(user);
        
        // Create new refresh token
        RefreshToken refreshToken = RefreshToken.builder()
            .userInfo(user)
            .token(UUID.randomUUID().toString())
            .expiryDate(Instant.now().plusMillis(refreshTokenExpiry))
            .build();
        
        return refreshTokenRepository.save(refreshToken);
    }

    // Modified: Verify expiration (unchanged)
    public RefreshToken verifyExpiration(RefreshToken token) {
        if (token.getExpiryDate().compareTo(Instant.now()) < 0) {
            refreshTokenRepository.delete(token);
            throw new RuntimeException("Refresh token expired. Please login again!");
        }
        return token;
    }

    public Optional<RefreshToken> findByToken(String token) {
        return refreshTokenRepository.findByToken(token);
    }
    
    // NEW: Update last used timestamp
    public RefreshToken updateLastUsed(RefreshToken token) {
        token.setLastUsedAt(Instant.now());
        return refreshTokenRepository.save(token);
    }
}
```

---

**📁 FILE: `RefreshToken.java` - ADD FIELDS**

```java
@Entity
@Data
@AllArgsConstructor
@NoArgsConstructor
@Builder
@Table(name = "tokens")
public class RefreshToken {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private String id;

    private String token;
    private Instant expiryDate;
    
    // NEW: Track when token was last used
    private Instant lastUsedAt;
    
    // NEW: Track when token was created
    private Instant createdAt;

    @OneToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "user_id", referencedColumnName = "user_id")
    private UserInfo userInfo;
    
    // Add this before saving
    @PrePersist
    public void prePersist() {
        createdAt = Instant.now();
        lastUsedAt = Instant.now();
    }
}
```

---

**📁 FILE: `RefreshTokenRepository.java` - ADD METHOD**

```java
@Repository
public interface RefreshTokenRepository extends CrudRepository<RefreshToken, String> {
    
    Optional<RefreshToken> findByToken(String token);
    
    // NEW: Delete all tokens for a user
    void deleteByUserInfo(UserInfo userInfo);
    
    // NEW: Find tokens not used in X days
    @Query("SELECT rt FROM RefreshToken rt WHERE rt.lastUsedAt < :cutoffDate")
    List<RefreshToken> findInactiveTokens(@Param("cutoffDate") Instant cutoffDate);
}
```

---

**📁 FILE: `TokenController.java` - MODIFIED REFRESH ENDPOINT**

```java
@PostMapping("auth/v1/refreshToken")
public JwtResponseDTO refreshToken(@RequestBody RefreshTokenRequestDTO refreshTokenRequestDTO) {
    
    return refreshTokenService.findByToken(refreshTokenRequestDTO.getToken())
        .map(refreshTokenService::verifyExpiration)  // Check if expired
        .map(oldToken -> {
            // CHANGE 1: Update last used timestamp
            refreshTokenService.updateLastUsed(oldToken);
            
            // CHANGE 2: Create NEW refresh token (rotate)
            RefreshToken newRefreshToken = refreshTokenService.createRefreshToken(
                oldToken.getUserInfo().getUsername()
            );
            
            // CHANGE 3: Delete OLD refresh token
            refreshTokenService.deleteToken(oldToken);
            
            // CHANGE 4: Generate new access token
            String accessToken = jwtService.GenerateToken(
                oldToken.getUserInfo().getUsername()
            );
            
            // CHANGE 5: Return BOTH new tokens
            return JwtResponseDTO.builder()
                .accessToken(accessToken)
                .token(newRefreshToken.getToken())  // NEW refresh token!
                .build();
        })
        .orElseThrow(() -> new RuntimeException("Refresh Token is not in DB!"));
}
```

---

**📁 FILE: `RefreshTokenService.java` - ADD DELETE METHOD**

```java
public void deleteToken(RefreshToken token) {
    refreshTokenRepository.delete(token);
}
```

---

### **Scheduled Task: Delete Inactive Tokens (30 Days)**

**📁 FILE: `TokenCleanupScheduler.java` - NEW FILE**

```java
package com.yourcompany.auth.scheduler;

import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.time.Instant;
import java.time.temporal.ChronoUnit;

@Component
@EnableScheduling  // Add this to your main application class or config
public class TokenCleanupScheduler {

    @Autowired
    private RefreshTokenRepository refreshTokenRepository;

    // Run every day at 2 AM
    @Scheduled(cron = "0 0 2 * * ?")
    public void deleteInactiveTokens() {
        // Calculate cutoff date (30 days ago)
        Instant cutoffDate = Instant.now().minus(30, ChronoUnit.DAYS);
        
        // Find and delete inactive tokens
        List<RefreshToken> inactiveTokens = 
            refreshTokenRepository.findInactiveTokens(cutoffDate);
        
        refreshTokenRepository.deleteAll(inactiveTokens);
        
        System.out.println("Deleted " + inactiveTokens.size() + " inactive tokens");
    }
}
```

---

**📁 FILE: `AuthApplication.java` - ENABLE SCHEDULING**

```java
@SpringBootApplication
@EnableScheduling  // ADD THIS
public class AuthApplication {
    public static void main(String[] args) {
        SpringApplication.run(AuthApplication.class, args);
    }
}
```

---

### **Behavior Summary:**

**Scenario 1: Active User**
```
Day 0: Login → Access Token (24h) + Refresh Token #1 (30 days)
Day 1: Refresh → New Access Token + NEW Refresh Token #2 (old #1 deleted)
Day 2: Refresh → New Access Token + NEW Refresh Token #3 (old #2 deleted)
...
Day 29: Refresh → New Access Token + NEW Refresh Token #30
Day 30: User stays active, tokens keep rotating ✅
```

**Scenario 2: Inactive User**
```
Day 0: Login → Access Token (24h) + Refresh Token #1
Day 1-29: User doesn't use app
Day 30: Scheduled task runs
        → lastUsedAt = Day 0 (30 days ago)
        → Token #1 deleted ❌
Day 31: User tries to refresh
        → Token not found in DB
        → Must login again 🔐
```

---

### **Migration SQL (Add New Columns):**

```sql
ALTER TABLE tokens 
ADD COLUMN last_used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;
```

---

### **Summary of Changes:**

✅ **Rotating Tokens:** Old refresh token deleted, new one created  
✅ **Activity Tracking:** `lastUsedAt` timestamp updated on each use  
✅ **Automatic Cleanup:** Scheduled task deletes tokens inactive for 30 days  
✅ **Security Benefit:** Limits refresh token lifetime to actual usage  

This is exactly how YouTube, Netflix, and most modern apps handle refresh tokens! 🎯
