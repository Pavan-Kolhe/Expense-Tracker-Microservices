# 🔥 STEP 2: SIGNUP REQUEST - COMPLETE DEEP DIVE

## 📨 **THE JOURNEY OF A SIGNUP REQUEST**

Let's trace what happens when a user sends this request:

```bash
POST http://localhost:9898/auth/v1/signup
Content-Type: application/json

{
  "user_name": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123!",
  "last_name": "Doe",
  "phone_number": 1234567890
}
```

---

## 🎯 **PHASE 1: REQUEST ARRIVAL (Spring Framework Layer)**

### **STEP 1: Tomcat Receives the HTTP Request**

**What Happens:**
```
HTTP Request → Tomcat Server (Port 9898) → DispatcherServlet
```

**MERN Equivalent:**
```javascript
// Express receives request
app.post('/auth/v1/signup', (req, res) => {
    // Your code here
});
```

**Spring Boot Magic:**
- Tomcat is **embedded** in your app (you didn't install it separately)
- **DispatcherServlet** is Spring's front controller (auto-configured)
- It routes requests to the right controller

**🔴 THIS IS SPRING FRAMEWORK BOILERPLATE - You didn't write this code!**

---

### **STEP 2: Spring Security Filter Chain Kicks In**

Before your controller code runs, the request passes through **Spring Security Filters**.

**Filter Chain Order:**
```
Request 
  ↓
[1] SecurityContextPersistenceFilter  (manages security context)
  ↓
[2] JwtAuthFilter (YOUR CUSTOM FILTER) ← We'll analyze this!
  ↓
[3] UsernamePasswordAuthenticationFilter (Spring's default)
  ↓
[4] ExceptionTranslationFilter (handles security exceptions)
  ↓
[5] FilterSecurityInterceptor (checks authorization)
  ↓
Controller (if all checks pass)
```

**MERN Equivalent:**
```javascript
// Express middleware chain
app.use(express.json());           // Parse JSON
app.use(authMiddleware);           // Your JWT middleware
app.use('/api/auth', authRoutes);  // Route to controller
```

---

### **📁 FILE: `JwtAuthFilter.java`** (YOUR CUSTOM FILTER)

Let's analyze this line by line:

```java
@Component  // ← SPRING FRAMEWORK BOILERPLATE: Marks this as a Spring-managed bean
@AllArgsConstructor  // ← LOMBOK BOILERPLATE: Generates constructor automatically
@Data  // ← LOMBOK BOILERPLATE: Generates getters/setters
public class JwtAuthFilter extends OncePerRequestFilter  // ← SPRING FRAMEWORK BOILERPLATE
{
    @Autowired  // ← SPRING FRAMEWORK BOILERPLATE: Dependency injection
    private final JwtService jwtService;
    
    @Autowired
    private final UserDetailServiceImpl userDetailsService;

    @Override  // ← SPRING FRAMEWORK REQUIREMENT: Override parent method
    protected void doFilterInternal(
        HttpServletRequest request,   // ← SPRING FRAMEWORK: Request object
        HttpServletResponse response,  // ← SPRING FRAMEWORK: Response object
        FilterChain filterChain        // ← SPRING FRAMEWORK: Next filter in chain
    ) throws ServletException, IOException {
        
        // 🟢 YOUR BUSINESS LOGIC STARTS HERE
        
        // Extract Authorization header
        String authHeader = request.getHeader("Authorization");
        String token = null;
        String username = null;
        
        // Check if header exists and starts with "Bearer "
        if(authHeader != null && authHeader.startsWith("Bearer ")){
            token = authHeader.substring(7); // Remove "Bearer " prefix
            username = jwtService.extractUsername(token);
        }

        // If token exists and user not yet authenticated
        if(username != null && SecurityContextHolder.getContext().getAuthentication() == null){
            // Load user details from database
            UserDetails userDetails = userDetailsService.loadUserByUsername(username);
            
            // Validate token
            if(jwtService.validateToken(token, userDetails)){
                // Create authentication token
                UsernamePasswordAuthenticationToken authenticationToken = 
                    new UsernamePasswordAuthenticationToken(
                        userDetails, 
                        null, 
                        userDetails.getAuthorities()
                    );
                
                // Set additional details
                authenticationToken.setDetails(
                    new WebAuthenticationDetailsSource().buildDetails(request)
                );
                
                // Store authentication in SecurityContext
                SecurityContextHolder.getContext().setAuthentication(authenticationToken);
            }
        }
        
        // 🟢 YOUR BUSINESS LOGIC ENDS HERE
        
        // ← SPRING FRAMEWORK REQUIREMENT: Pass to next filter
        filterChain.doFilter(request, response);
    }
}
```

**MERN Equivalent:**
```javascript
// JWT middleware in Express
const jwtMiddleware = async (req, res, next) => {
    const authHeader = req.headers.authorization;
    
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
        return next(); // No token, continue
    }
    
    const token = authHeader.substring(7);
    
    try {
        const decoded = jwt.verify(token, process.env.JWT_SECRET);
        const user = await User.findById(decoded.userId);
        
        if (user) {
            req.user = user; // Attach user to request
        }
    } catch (error) {
        console.error('Invalid token');
    }
    
    next(); // Continue to next middleware
};
```

**🔴 KEY DIFFERENCES:**

| Aspect | MERN | Spring Boot |
|--------|------|-------------|
| **Where auth stored** | `req.user` | `SecurityContextHolder` (thread-local) |
| **Token validation** | `jwt.verify()` | `jwtService.validateToken()` |
| **User loading** | `User.findById()` | `userDetailsService.loadUserByUsername()` |
| **Next step** | `next()` | `filterChain.doFilter()` |

---

### **STEP 3: SecurityConfig Checks URL Permissions**

**📁 FILE: `SecurityConfig.java`**

```java
@Configuration  // ← SPRING FRAMEWORK BOILERPLATE: Marks as config class
@EnableMethodSecurity  // ← SPRING FRAMEWORK BOILERPLATE: Enables @PreAuthorize
@Data  // ← LOMBOK BOILERPLATE
public class SecurityConfig {

    @Bean  // ← SPRING FRAMEWORK BOILERPLATE: Registers as Spring bean
    public SecurityFilterChain securityFilterChain(
        HttpSecurity http, 
        JwtAuthFilter jwtAuthFilter
    ) throws Exception {
        
        return http
            // ← SPRING FRAMEWORK BOILERPLATE: Disable CSRF for stateless APIs
            .csrf(AbstractHttpConfigurer::disable)
            .cors(CorsConfigurer::disable)
            
            // 🟢 YOUR SECURITY RULES START HERE
            .authorizeHttpRequests(auth -> auth
                // These URLs are PUBLIC (no authentication needed)
                .requestMatchers(
                    "/auth/v1/login", 
                    "/auth/v1/refreshToken", 
                    "/auth/v1/signup"  // ← THIS IS WHY SIGNUP WORKS!
                ).permitAll()
                
                // All other URLs require authentication
                .anyRequest().authenticated()
            )
            // 🟢 YOUR SECURITY RULES END HERE
            
            // ← SPRING FRAMEWORK BOILERPLATE: Stateless session
            .sessionManagement(sess -> 
                sess.sessionCreationPolicy(SessionCreationPolicy.STATELESS)
            )
            .httpBasic(Customizer.withDefaults())
            
            // Add your custom JWT filter BEFORE Spring's default filter
            .addFilterBefore(
                jwtAuthFilter, 
                UsernamePasswordAuthenticationFilter.class
            )
            
            .authenticationProvider(authenticationProvider())
            .build();
    }
    
    // More beans below...
}
```

**What Happens for `/auth/v1/signup`:**

1. **JwtAuthFilter** runs: No JWT token? That's fine, move on
2. **SecurityConfig** checks: Is URL in `.permitAll()` list? **YES!**
3. ✅ **Request proceeds to controller** (no authentication required)

**MERN Equivalent:**
```javascript
// Public routes (no auth middleware)
app.post('/auth/v1/signup', signupController);
app.post('/auth/v1/login', loginController);

// Protected routes (auth middleware required)
app.get('/api/profile', authMiddleware, profileController);
```

---

## 🎯 **PHASE 2: CONTROLLER LAYER (Your Business Logic)**

### **STEP 4: DispatcherServlet Routes to AuthController**

Spring's **DispatcherServlet** maps the URL to your controller method.

**📁 FILE: `AuthController.java`**

```java
@AllArgsConstructor  // ← LOMBOK BOILERPLATE: Generates constructor
@RestController  // ← SPRING FRAMEWORK BOILERPLATE: Marks as REST controller
public class AuthController {

    @Autowired  // ← SPRING FRAMEWORK BOILERPLATE: Dependency injection
    private JwtService jwtService;

    @Autowired
    private RefreshTokenService refreshTokenService;

    @Autowired
    private UserDetailServiceImpl userDetailsService;

    @PostMapping("auth/v1/signup")  // ← SPRING FRAMEWORK: Maps POST /auth/v1/signup
    public ResponseEntity SignUp(
        @RequestBody UserInfoDto userInfoDto  // ← SPRING FRAMEWORK: Auto-parses JSON
    ){
        // 🟢 YOUR BUSINESS LOGIC STARTS HERE
        
        try{
            // Step 1: Create user in database
            Boolean isSignUped = userDetailsService.signupUser(userInfoDto);
            
            // Step 2: Check if user already exists
            if(Boolean.FALSE.equals(isSignUped)){
                return new ResponseEntity<>("Already Exist", HttpStatus.BAD_REQUEST);
            }
            
            // Step 3: Create refresh token
            RefreshToken refreshToken = 
                refreshTokenService.createRefreshToken(userInfoDto.getUsername());
            
            // Step 4: Generate JWT access token
            String jwtToken = jwtService.GenerateToken(userInfoDto.getUsername());
            
            // Step 5: Return tokens to client
            return new ResponseEntity<>(
                JwtResponseDTO.builder()
                    .accessToken(jwtToken)
                    .token(refreshToken.getToken())
                    .build(), 
                HttpStatus.OK
            );
            
        } catch (Exception ex){
            return new ResponseEntity<>(
                "Exception in User Service", 
                HttpStatus.INTERNAL_SERVER_ERROR
            );
        }
        
        // 🟢 YOUR BUSINESS LOGIC ENDS HERE
    }
}
```

**MERN Equivalent:**
```javascript
// Express controller
router.post('/auth/v1/signup', async (req, res) => {
    try {
        // Step 1: Create user
        const isSignedUp = await userService.signupUser(req.body);
        
        if (!isSignedUp) {
            return res.status(400).json({ message: 'Already Exist' });
        }
        
        // Step 2: Create refresh token
        const refreshToken = await refreshTokenService.create(req.body.username);
        
        // Step 3: Generate JWT
        const jwtToken = jwt.sign(
            { username: req.body.username },
            process.env.JWT_SECRET,
            { expiresIn: '24h' }
        );
        
        // Step 4: Return tokens
        return res.status(200).json({
            accessToken: jwtToken,
            token: refreshToken.token
        });
        
    } catch (error) {
        return res.status(500).json({ message: 'Exception in User Service' });
    }
});
```

**🔴 KEY DIFFERENCES:**

| Feature | MERN | Spring Boot |
|---------|------|-------------|
| **JSON Parsing** | Manual: `express.json()` | Auto: `@RequestBody` |
| **Dependency Injection** | Manual imports | Auto: `@Autowired` |
| **Response Building** | `res.status().json()` | `ResponseEntity<>` |
| **HTTP Status** | Manual codes | Type-safe enums: `HttpStatus.OK` |
| **Route Mapping** | `router.post('/signup')` | `@PostMapping("signup")` |

---

### **🔍 DEEP DIVE: JSON → Java Object Conversion**

**The Request JSON:**
```json
{
  "user_name": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123!",
  "last_name": "Doe",
  "phone_number": 1234567890
}
```

**How Spring Converts It:**

**📁 FILE: `UserInfoDto.java`**

```java
@Getter  // ← LOMBOK BOILERPLATE: Generates getters
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)  // ← JACKSON LIBRARY
public class UserInfoDto extends UserInfo {  // ← JAVA INHERITANCE
    private String userName;  // Maps to "user_name" in JSON
    private String lastName;  // Maps to "last_name"
    private Long phoneNumber; // Maps to "phone_number"
    private String email;
}
```

**What Happens Behind the Scenes:**

1. **Jackson Library** (included with Spring Boot) parses JSON
2. **Snake case → Camel case** conversion happens automatically
3. `@JsonNaming` tells Jackson: `user_name` → `userName`
4. Spring creates a `UserInfoDto` object with all fields populated

**MERN Equivalent:**
```javascript
// Express automatically parses JSON (with express.json())
router.post('/signup', (req, res) => {
    const { user_name, email, password, last_name, phone_number } = req.body;
    // You manually access fields
});

// Or with TypeScript:
interface UserInfoDto {
    user_name: string;
    email: string;
    password: string;
    last_name: string;
    phone_number: number;
}
```

**Why This Inheritance?**

```java
public class UserInfoDto extends UserInfo
```

- `UserInfoDto` is for **incoming requests** (client → server)
- `UserInfo` is the **database entity**
- Inheritance means `UserInfoDto` has all fields from `UserInfo` + additional fields

---

## 🎯 **PHASE 3: SERVICE LAYER (Business Logic)**

### **STEP 5: UserDetailServiceImpl.signupUser()**

**📁 FILE: `UserDetailServiceImpl.java`**

```java
@Component  // ← SPRING FRAMEWORK BOILERPLATE: Spring-managed bean
@AllArgsConstructor  // ← LOMBOK BOILERPLATE
@Data  // ← LOMBOK BOILERPLATE
public class UserDetailServiceImpl implements UserDetailsService {  // ← SPRING SECURITY REQUIREMENT

    private final UserRepository userRepository;  // ← Injected by Spring
    private final PasswordEncoder passwordEncoder;  // ← Injected by Spring

    // 🔴 SPRING SECURITY REQUIREMENT: Must implement this method
    @Override
    public UserDetails loadUserByUsername(String username) 
        throws UsernameNotFoundException {
        
        UserInfo user = userRepository.findByUsername(username);
        
        if(user == null){
            throw new UsernameNotFoundException("could not found the user !!");
        }
        
        return new CustomUserDetails(user);  // Wrap in Spring Security format
    }

    // 🟢 YOUR CUSTOM BUSINESS LOGIC
    public Boolean signupUser(UserInfoDto userInfoDto){
        
        // Step 1: Validate user input
        if(!ValidationUtil.validateUser(userInfoDto)){
            return false;  // Invalid email/password format
        }
        
        // Step 2: Hash the password
        userInfoDto.setPassword(
            passwordEncoder.encode(userInfoDto.getPassword())
        );

        // Step 3: Check if user already exists
        if(Objects.nonNull(checkIfUserAlreadyExists(userInfoDto))){
            return false;  // User already exists
        }

        // Step 4: Generate unique user ID
        String userId = UUID.randomUUID().toString();

        // Step 5: Save user to database
        userRepository.save(
            new UserInfo(
                userId,
                userInfoDto.getUsername(),
                userInfoDto.getPassword(),
                new HashSet<>()  // Empty roles set
            )
        );
        
        return true;  // Success!
    }
    
    // 🟢 YOUR CUSTOM BUSINESS LOGIC
    public UserInfo checkIfUserAlreadyExists(UserInfoDto user){
        return userRepository.findByUsername(user.getUsername());
    }
}
```

**MERN Equivalent:**
```javascript
// User service in Node.js
class UserService {
    async signupUser(userDto) {
        // Step 1: Validate
        if (!validateUser(userDto)) {
            return false;
        }
        
        // Step 2: Hash password
        const hashedPassword = await bcrypt.hash(userDto.password, 10);
        
        // Step 3: Check if exists
        const existingUser = await User.findOne({ username: userDto.username });
        if (existingUser) {
            return false;
        }
        
        // Step 4: Generate ID
        const userId = uuidv4();
        
        // Step 5: Save to database
        await User.create({
            userId,
            username: userDto.username,
            password: hashedPassword,
            roles: []
        });
        
        return true;
    }
}
```

**🔴 WHAT'S SPRING BOOT BOILERPLATE HERE:**

1. **`@Component`** - Required to make this a Spring bean
2. **`implements UserDetailsService`** - Spring Security contract
3. **`loadUserByUsername()`** - Spring Security requirement
4. **Constructor injection** - Spring DI pattern
5. **`UserDetails` return type** - Spring Security format

**🟢 WHAT'S YOUR BUSINESS LOGIC:**

1. **`signupUser()` method** - Your custom logic
2. **Validation logic** - Your validation rules
3. **Password hashing** - Your security implementation
4. **Duplicate check** - Your business rule
5. **User creation** - Your data model

---

### **📁 FILE: `ValidationUtil.java`** (YOUR CUSTOM CODE)

```java
public class ValidationUtil {
    // 🟢 YOUR CUSTOM REGEX PATTERNS
    private static final String EMAIL_REGEX = "^[A-Za-z0-9+_.-]+@[A-Za-z0-9.-]+$";
    private static final String PASSWORD_REGEX =
            "^(?=.*[a-z])(?=.*[A-Z])(?=.*\\d)(?=.*[@$!%*?&])[A-Za-z\\d@$!%*?&]{8,}$";

    // 🟢 YOUR CUSTOM VALIDATION LOGIC
    public static Boolean validateUser(UserInfoDto user) {
        if (user == null) return Boolean.FALSE;

        String email = user.getEmail();
        String password = user.getPassword();

        // Check email format
        if (email == null || !email.matches(EMAIL_REGEX)) {
            return Boolean.FALSE;
        }

        // Check password requirements:
        // - At least 8 characters
        // - One uppercase letter
        // - One lowercase letter
        // - One digit
        // - One special character
        if (password == null || !password.matches(PASSWORD_REGEX)) {
            return Boolean.FALSE;
        }

        return Boolean.TRUE;
    }
}
```

**MERN Equivalent:**
```javascript
// Validation utility
const validateUser = (user) => {
    const emailRegex = /^[A-Za-z0-9+_.-]+@[A-Za-z0-9.-]+$/;
    const passwordRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/;
    
    if (!user) return false;
    
    if (!user.email || !emailRegex.test(user.email)) {
        return false;
    }
    
    if (!user.password || !passwordRegex.test(user.password)) {
        return false;
    }
    
    return true;
};
```

**🟢 THIS IS 100% YOUR CUSTOM CODE - No Spring boilerplate!**

---

## 🎯 **PHASE 4: REPOSITORY LAYER (Database Access)**

### **STEP 6: UserRepository Saves to Database**

**📁 FILE: `UserRepository.java`**

```java
@Repository  // ← SPRING FRAMEWORK BOILERPLATE: Marks as repository
public interface UserRepository extends CrudRepository<UserInfo, Long> {
    //                                     ↑ SPRING DATA JPA BOILERPLATE
    
    // 🟢 YOUR CUSTOM QUERY METHOD
    public UserInfo findByUsername(String username);
    
    // Spring Data JPA Auto-generates SQL:
    // SELECT * FROM users WHERE username = ?
}
```

**🤯 SPRING BOOT MAGIC: You DON'T write the implementation!**

**What Spring Data JPA Does:**

1. **Sees method name:** `findByUsername`
2. **Breaks it down:**
   - `find` = SELECT query
   - `By` = WHERE clause
   - `Username` = Column name
3. **Auto-generates SQL:**
   ```sql
   SELECT * FROM users WHERE username = ?
   ```
4. **Executes query and returns `UserInfo` object**

**MERN Equivalent:**
```javascript
// Mongoose model
const User = mongoose.model('User', userSchema);

// You write queries manually:
const findByUsername = async (username) => {
    return await User.findOne({ username });
};

const save = async (userData) => {
    const user = new User(userData);
    return await user.save();
};
```

**🔴 KEY DIFFERENCE:**

- **MERN:** You write database queries
- **Spring Boot:** You write method names, Spring generates queries

**More Examples of Spring Data JPA Magic:**

```java
// Method Name → Generated SQL

findByEmail(String email)
→ SELECT * FROM users WHERE email = ?

findByUsernameAndEmail(String username, String email)
→ SELECT * FROM users WHERE username = ? AND email = ?

findByAgeGreaterThan(int age)
→ SELECT * FROM users WHERE age > ?

countByRole(String role)
→ SELECT COUNT(*) FROM users WHERE role = ?

deleteByUsername(String username)
→ DELETE FROM users WHERE username = ?
```

---

## 🎯 **PHASE 5: ENTITY LAYER (Database Model)**

### **STEP 7: UserInfo Entity → Database Table**

**📁 FILE: `UserInfo.java`**

```java
@Entity  // ← SPRING FRAMEWORK BOILERPLATE: Marks as database entity
@Data  // ← LOMBOK BOILERPLATE: Generates getters/setters
@AllArgsConstructor  // ← LOMBOK BOILERPLATE: Generates constructor
@NoArgsConstructor  // ← LOMBOK BOILERPLATE: Generates no-arg constructor
@ToString  // ← LOMBOK BOILERPLATE: Generates toString()
@Table(name = "users")  // ← SPRING FRAMEWORK: Maps to "users" table
public class UserInfo {

    @Id  // ← SPRING FRAMEWORK BOILERPLATE: Primary key
    @Column(name = "user_id")  // ← SPRING FRAMEWORK: Column mapping
    private String userId;

    private String username;  // ← YOUR FIELD: Auto-maps to "username" column
    private String password;  // ← YOUR FIELD: Auto-maps to "password" column

    // ← SPRING FRAMEWORK BOILERPLATE: Many-to-Many relationship
    @ManyToMany(fetch = FetchType.EAGER)
    @JoinTable(
            name = "users_roles",  // Join table name
            joinColumns = @JoinColumn(name = "user_id"),
            inverseJoinColumns = @JoinColumn(name = "role_id")
    )
    private Set<UserRole> roles = new HashSet<>();
}
```

**What Hibernate (JPA Implementation) Does:**

**Automatically Creates This SQL:**

```sql
CREATE TABLE users (
    user_id VARCHAR(255) PRIMARY KEY,
    username VARCHAR(255),
    password VARCHAR(255)
);

CREATE TABLE users_roles (
    user_id VARCHAR(255),
    role_id BIGINT,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (role_id) REFERENCES user_role(id)
);
```

**MERN Equivalent:**

```javascript
// Mongoose schema
const userSchema = new mongoose.Schema({
    userId: { type: String, required: true },
    username: { type: String, required: true, unique: true },
    password: { type: String, required: true },
    roles: [{ type: mongoose.Schema.Types.ObjectId, ref: 'Role' }]
});

const User = mongoose.model('User', userSchema);
```

**🔴 KEY DIFFERENCES:**

| Feature | MERN (MongoDB) | Spring Boot (SQL) |
|---------|----------------|-------------------|
| **Schema** | Flexible (schema-less) | Strict (enforced by SQL) |
| **Relationships** | References (ObjectId) | Foreign Keys (SQL constraints) |
| **Table Creation** | Auto on first insert | Auto from @Entity annotations |
| **Join Tables** | Not needed (embedded arrays) | Required for Many-to-Many |
| **Validation** | Schema-level or app-level | Database-level constraints |

---

### **🔍 UNDERSTANDING @ManyToMany**

**The Relationship:**
- One **User** can have many **Roles**
- One **Role** can belong to many **Users**

**How It Works:**

```
users table          users_roles table        user_role table
+---------+          +---------+---------+    +----+-------+
| user_id |          | user_id | role_id |    | id | name  |
| john123 |    ←──→  | john123 | 1       | ←→ | 1  | ADMIN |
+---------+          | john123 | 2       |    | 2  | USER  |
                     | jane456 | 2       |    +----+-------+
                     +---------+---------+
```

**In Code:**

```java
// When you save a user:
UserInfo user = new UserInfo();
user.setUserId("john123");
user.setUsername("john");
user.setRoles(new HashSet<>());  // Empty for now

userRepository.save(user);

// Hibernate executes:
// INSERT INTO users (user_id, username, password) VALUES (?, ?, ?);
```

---

## 🎯 **PHASE 6: TOKEN GENERATION**

### **STEP 8: RefreshTokenService.createRefreshToken()**

**📁 FILE: `RefreshTokenService.java`**

```java
@Service  // ← SPRING FRAMEWORK BOILERPLATE: Service bean
public class RefreshTokenService {

    // ← SPRING FRAMEWORK PATTERN: Constructor injection (recommended)
    private final RefreshTokenRepository refreshTokenRepository;
    private final UserRepository userRepository;

    public RefreshTokenService(
        UserRepository userRepository, 
        RefreshTokenRepository refreshTokenRepository
    ) {
        this.userRepository = userRepository;
        this.refreshTokenRepository = refreshTokenRepository;
    }

    @Value("${REFRESH_TOKEN_EXPIRY}")  // ← SPRING FRAMEWORK: Inject from properties
    private Long refreshTokenExpiry;

    // 🟢 YOUR BUSINESS LOGIC
    public RefreshToken createRefreshToken(String username){
        // Step 1: Find user by username
        UserInfo userInfoExtracted = userRepository.findByUsername(username);

        // Step 2: Build refresh token using Builder pattern
        RefreshToken refreshToken = RefreshToken.builder()
                .userInfo(userInfoExtracted)
                .token(UUID.randomUUID().toString())  // Random token
                .expiryDate(Instant.now().plusMillis(refreshTokenExpiry))  // 30 days
                .build();

        // Step 3: Save to database
        return refreshTokenRepository.save(refreshToken);
    }
}
```

**MERN Equivalent:**

```javascript
// Refresh token service
class RefreshTokenService {
    async createRefreshToken(username) {
        // Step 1: Find user
        const user = await User.findOne({ username });
        
        // Step 2: Create refresh token
        const refreshToken = {
            userId: user._id,
            token: uuidv4(),
            expiryDate: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000) // 30 days
        };
        
        // Step 3: Save to database
        return await RefreshToken.create(refreshToken);
    }
}
```

---

### **STEP 9: JwtService.GenerateToken()**

**📁 FILE: `JwtService.java`**

```java
@Service  // ← SPRING FRAMEWORK BOILERPLATE
public class JwtService {

    @Value("${jwt.secret}")  // ← SPRING FRAMEWORK: Inject from properties
    private String SECRET;
    
    @Value("${jwt.expiration:86400000}")  // Default: 24 hours
    private Long EXPIRATION;

    // 🟢 YOUR BUSINESS LOGIC
    public String GenerateToken(String username){
        Map<String, Object> claims = new HashMap<>();
        return createToken(claims, username);
    }

    // 🟢 YOUR BUSINESS LOGIC
    private String createToken(Map<String, Object> claims, String username) {
        return Jwts.builder()  // ← JJWT LIBRARY: JWT builder
                .setClaims(claims)
                .setSubject(username)  // Username in "sub" claim
                .setIssuedAt(new Date(System.currentTimeMillis()))
                .setExpiration(new Date(System.currentTimeMillis() + EXPIRATION))
                .signWith(getSignKey(), SignatureAlgorithm.HS256)  // Sign with HS256
                .compact();  // Build the JWT string
    }

    // 🟢 YOUR BUSINESS LOGIC
    private Key getSignKey() {
        byte[] keyBytes = Decoders.BASE64.decode(SECRET);
        return Keys.hmacShaKeyFor(keyBytes);
    }
}
```

**Generated JWT Structure:**

```
eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJqb2huX2RvZSIsImlhdCI6MTcwNjU0NjQwMCwiZXhwIjoxNzA2NjMyODAwfQ.signature

Header:           Payload:                    Signature:
{                 {                           HMACSHA256(
  "alg": "HS256",   "sub": "john_doe",         base64UrlEncode(header) + "." +
  "typ": "JWT"      "iat": 1706546400,         base64UrlEncode(payload),
}                   "exp": 1706632800          secret
                  }                           )
```

**MERN Equivalent:**

```javascript
const jwt = require('jsonwebtoken');

const generateToken = (username) => {
    return jwt.sign(
        { sub: username },  // Payload
        process.env.JWT_SECRET,  // Secret key
        { 
            algorithm: 'HS256',
            expiresIn: '24h'  // Expiration
        }
    );
};
```

---

## 🎯 **PHASE 7: RESPONSE BUILDING**

### **STEP 10: Building JwtResponseDTO**

**📁 FILE: `JwtResponseDTO.java`**

```java
@Data  // ← LOMBOK BOILERPLATE: Generates getters/setters
@AllArgsConstructor  // ← LOMBOK BOILERPLATE: Generates constructor
@NoArgsConstructor  // ← LOMBOK BOILERPLATE: Generates no-arg constructor
@Builder  // ← LOMBOK BOILERPLATE: Enables builder pattern
public class JwtResponseDTO {
    private String accessToken;
    private String token;  // Refresh token
}
```

**Using the Builder Pattern:**

```java
// In AuthController:
JwtResponseDTO.builder()
    .accessToken(jwtToken)
    .token(refreshToken.getToken())
    .build()
```

**What Lombok Generates (Behind the Scenes):**

```java
// This code is auto-generated, you don't write it!
public class JwtResponseDTO {
    private String accessToken;
    private String token;

    public static JwtResponseDTOBuilder builder() {
        return new JwtResponseDTOBuilder();
    }

    public static class JwtResponseDTOBuilder {
        private String accessToken;
        private String token;

        public JwtResponseDTOBuilder accessToken(String accessToken) {
            this.accessToken = accessToken;
            return this;
        }

        public JwtResponseDTOBuilder token(String token) {
            this.token = token;
            return this;
        }

        public JwtResponseDTO build() {
            return new JwtResponseDTO(accessToken, token);
        }
    }
}
```

**MERN Equivalent:**

```javascript
// You manually create the response object
const response = {
    accessToken: jwtToken,
    token: refreshToken.token
};

return res.json(response);
```

---

### **STEP 11: Returning ResponseEntity**

**In AuthController:**

```java
return new ResponseEntity<>(
    JwtResponseDTO.builder()
        .accessToken(jwtToken)
        .token(refreshToken.getToken())
        .build(), 
    HttpStatus.OK  // 200 status code
);
```

**What Spring Does:**

1. **Serializes object to JSON** (using Jackson)
2. **Sets HTTP status code** (200 OK)
3. **Sets Content-Type header** (application/json)
4. **Writes response to client**

**Actual HTTP Response:**

```http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 245

{
  "accessToken": "eyJhbGciOiJIUzI1NiJ9...",
  "token": "550e8400-e29b-41d4-a716-446655440000"
}
```

**MERN Equivalent:**

```javascript
return res.status(200).json({
    accessToken: jwtToken,
    token: refreshToken.token
});
```

---

## 📊 **COMPLETE SIGNUP FLOW SUMMARY**

### **Step-by-Step Execution:**

```
1. HTTP Request arrives at Tomcat (Port 9898)
   ↓
2. DispatcherServlet receives request
   ↓
3. Spring Security Filter Chain:
   ├─ JwtAuthFilter (runs but allows public URLs)
   ├─ SecurityConfig checks permissions
   └─ ✅ /auth/v1/signup is in permitAll()
   ↓
4. Request routed to AuthController.SignUp()
   ├─ JSON → UserInfoDto conversion (Jackson)
   └─ Dependencies injected (@Autowired)
   ↓
5. UserDetailServiceImpl.signupUser()
   ├─ ValidationUtil.validateUser() → Checks email/password format
   ├─ PasswordEncoder.encode() → Hashes password (BCrypt)
   ├─ UserRepository.findByUsername() → Checks if user exists
   └─ UserRepository.save() → Saves to database
   ↓
6. Database Layer (Hibernate/JPA):
   ├─ Generates SQL: INSERT INTO users...
   ├─ Executes query on MySQL
   └─ Returns saved UserInfo entity
   ↓
7. RefreshTokenService.createRefreshToken()
   ├─ Generates UUID token
   ├─ Sets expiry (30 days)
   └─ Saves to refresh_token table
   ↓
8. JwtService.GenerateToken()
   ├─ Creates JWT with username in "sub" claim
   ├─ Signs with HMAC-SHA256
   └─ Returns JWT string
   ↓
9. Build JwtResponseDTO (Lombok Builder)
   ├─ accessToken: JWT token
   └─ token: Refresh token
   ↓
10. Return ResponseEntity
    ├─ Jackson serializes to JSON
    ├─ Sets HTTP 200 OK
    └─ Sends response to client
```

---

## 🔴 **BOILERPLATE vs YOUR CODE BREAKDOWN**

### **🔴 SPRING FRAMEWORK BOILERPLATE (You didn't write, Spring requires):**

1. **Annotations:**
   - `@SpringBootApplication`
   - `@RestController`
   - `@PostMapping`
   - `@RequestBody`
   - `@Autowired`
   - `@Service`
   - `@Repository`
   - `@Entity`
   - `@Configuration`
   - `@Bean`
   - `@Component`

2. **Classes/Interfaces:**
   - `SpringApplication.run()`
   - `ResponseEntity<>`
   - `HttpStatus` enums
   - `OncePerRequestFilter`
   - `UserDetailsService` interface
   - `CrudRepository` interface
   - `HttpServletRequest/Response`
   - `FilterChain`
   - `SecurityContextHolder`

3. **Configuration:**
   - `SecurityFilterChain` setup
   - `AuthenticationProvider` configuration
   - `PasswordEncoder` bean
   - Session management
   - CORS/CSRF settings

### **🔴 LOMBOK BOILERPLATE (You didn't write, Lombok generates):**

1. `@Data` - Generates getters/setters
2. `@AllArgsConstructor` - Generates constructor
3. `@NoArgsConstructor` - Generates no-arg constructor
4. `@Builder` - Generates builder pattern
5. `@ToString` - Generates toString()
6. `@Getter` - Generates getters only

### **🟢 YOUR ACTUAL BUSINESS LOGIC:**

1. **ValidationUtil** - Email/password validation
2. **signupUser()** - User registration logic
3. **createRefreshToken()** - Token generation logic
4. **GenerateToken()** - JWT creation logic
5. **Database model fields** - username, password, etc.
6. **findByUsername()** method name - Query derivation
7. **Security rules** - Which URLs are public
8. **JWT configuration** - Secret key, expiration time
9. **Database configuration** - Connection details
10. **Business error handling** - "Already Exist" message

---

## 🎓 **WHY SPRING BOOT DOES IT THIS WAY**

### **1. Separation of Concerns:**
- **Controller** - Handle HTTP
- **Service** - Business logic
- **Repository** - Database access
- **Entity** - Data model

**MERN:** You can mix all these in one file (not recommended but possible)

### **2. Dependency Injection Benefits:**
```java
// Spring manages object creation and lifecycle
@Autowired
private JwtService jwtService;  // Spring creates and injects this

// MERN: You manually create instances
const jwtService = new JwtService();  // You manage this
```

**Advantages:**
- Easy testing (can inject mocks)
- Loose coupling (swap implementations easily)
- Single instance shared across app (singleton)

### **3. Convention Over Configuration:**
- **MERN:** You decide everything (more flexible, more code)
- **Spring Boot:** Follow conventions, write less code

**Example:**
```java
// Spring: Just name the method correctly
findByUsername(String username)  // Auto-generates SQL

// MERN: Write the full query
User.findOne({ username: username })
```

### **4. Type Safety:**
```java
// Compile-time error checking
public ResponseEntity<JwtResponseDTO> SignUp(UserInfoDto dto)
// ↑ Type mismatch caught at compile time

// JavaScript: Runtime errors only
const signUp = (dto) => { ... }  // No type checking
```

### **5. Enterprise Features Out-of-Box:**
- Transaction management
- Security framework
- Caching
- Monitoring (Actuator)
- Batch processing

---

## 🚀 **NEXT STEPS**

In the next document, I'll explain:

1. **LOGIN REQUEST FLOW** - How authentication works
2. **REFRESH TOKEN FLOW** - How to get new access tokens
3. **PROTECTED ENDPOINT FLOW** - How JWT validation works
4. **Database Schema Deep Dive** - How tables are structured
5. **Spring Security Architecture** - Complete security flow

**Ready?** Let me know if you have any questions about the SIGNUP flow! 🔥
