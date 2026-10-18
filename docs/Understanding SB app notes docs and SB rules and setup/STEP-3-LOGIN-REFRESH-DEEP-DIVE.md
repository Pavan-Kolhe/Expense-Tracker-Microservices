# 🔐 STEP 3: LOGIN & REFRESH TOKEN - COMPLETE DEEP DIVE

## 📨 **PART A: LOGIN REQUEST FLOW**

### **The Journey of a Login Request**

When a user sends this request:

```bash
POST http://localhost:9898/auth/v1/login
Content-Type: application/json

{
  "username": "john_doe",
  "password": "SecurePass123!"
}
```

---

## 🎯 **PHASE 1: REQUEST ARRIVAL & SECURITY CHECKS**

### **STEP 1: Same as Signup - Filter Chain Runs**

```
Request 
  ↓
[1] Tomcat receives on Port 9898
  ↓
[2] DispatcherServlet routes request
  ↓
[3] Spring Security Filter Chain:
    ├─ JwtAuthFilter (no token in login request, passes through)
    ├─ SecurityConfig checks URL permissions
    └─ ✅ /auth/v1/login is in permitAll() list
  ↓
[4] Request reaches TokenController.AuthenticateAndGetToken()
```

**MERN Equivalent:**
```javascript
// Login is typically a public route (no auth middleware)
router.post('/auth/v1/login', loginController);
```

---

## 🎯 **PHASE 2: CONTROLLER RECEIVES LOGIN REQUEST**

### **📁 FILE: `TokenController.java`**

```java
@Controller  // ← SPRING FRAMEWORK BOILERPLATE: Marks as controller
public class TokenController {

    @Autowired  // ← SPRING FRAMEWORK BOILERPLATE: DI
    private AuthenticationManager authenticationManager;

    @Autowired
    private RefreshTokenService refreshTokenService;

    @Autowired
    private JwtService jwtService;

    @PostMapping("auth/v1/login")  // ← SPRING FRAMEWORK: Route mapping
    public ResponseEntity AuthenticateAndGetToken(
        @RequestBody AuthRequestDTO authRequestDTO  // ← Auto-parses JSON
    ){
        // 🟢 YOUR BUSINESS LOGIC STARTS HERE
        
        try {
            // STEP 1: Attempt authentication
            Authentication authentication = authenticationManager.authenticate(
                new UsernamePasswordAuthenticationToken(
                    authRequestDTO.getUsername(), 
                    authRequestDTO.getPassword()
                )
            );

            // STEP 2: Check if authentication succeeded
            if(authentication.isAuthenticated()){
                // STEP 3: Create refresh token
                RefreshToken refreshToken = 
                    refreshTokenService.createRefreshToken(authRequestDTO.getUsername());
                
                // STEP 4: Generate JWT access token
                return new ResponseEntity<>(
                    JwtResponseDTO.builder()
                        .accessToken(jwtService.GenerateToken(authRequestDTO.getUsername()))
                        .token(refreshToken.getToken())
                        .build(), 
                    HttpStatus.OK
                );
            } else {
                return new ResponseEntity<>("Authentication failed", HttpStatus.UNAUTHORIZED);
            }

        } catch (UsernameNotFoundException e) {
            return new ResponseEntity<>("Invalid user request", HttpStatus.BAD_REQUEST);
        } catch (BadCredentialsException e) {
            return new ResponseEntity<>("Invalid username or password", HttpStatus.UNAUTHORIZED);
        } catch (Exception e) {
            return new ResponseEntity<>("Exception in User Service", HttpStatus.INTERNAL_SERVER_ERROR);
        }
        
        // 🟢 YOUR BUSINESS LOGIC ENDS HERE
    }
}
```

**MERN Equivalent:**
```javascript
router.post('/auth/v1/login', async (req, res) => {
    try {
        const { username, password } = req.body;
        
        // Step 1: Find user
        const user = await User.findOne({ username });
        if (!user) {
            return res.status(400).json({ message: 'Invalid user request' });
        }
        
        // Step 2: Verify password
        const isValidPassword = await bcrypt.compare(password, user.password);
        if (!isValidPassword) {
            return res.status(401).json({ message: 'Invalid username or password' });
        }
        
        // Step 3: Create refresh token
        const refreshToken = await RefreshToken.create({
            userId: user._id,
            token: uuidv4(),
            expiryDate: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000)
        });
        
        // Step 4: Generate JWT
        const accessToken = jwt.sign(
            { sub: username },
            process.env.JWT_SECRET,
            { expiresIn: '24h' }
        );
        
        return res.status(200).json({ accessToken, token: refreshToken.token });
        
    } catch (error) {
        return res.status(500).json({ message: 'Exception in User Service' });
    }
});
```

---

## 🔥 **THE MAGIC: `authenticationManager.authenticate()`**

This is where **Spring Security does the heavy lifting**. Let me break it down:

### **What Happens Inside `authenticationManager.authenticate()`:**

```java
Authentication authentication = authenticationManager.authenticate(
    new UsernamePasswordAuthenticationToken(
        authRequestDTO.getUsername(),    // "john_doe"
        authRequestDTO.getPassword()     // "SecurePass123!"
    )
);
```

**Behind the Scenes (Step-by-Step):**

```
1. AuthenticationManager receives the token
   ↓
2. Delegates to AuthenticationProvider
   ↓
3. AuthenticationProvider calls UserDetailsService.loadUserByUsername()
   ↓
4. Your UserDetailServiceImpl.loadUserByUsername() runs:
   ├─ Queries database: userRepository.findByUsername("john_doe")
   ├─ Gets UserInfo from database
   └─ Wraps in CustomUserDetails (Spring Security format)
   ↓
5. AuthenticationProvider compares passwords:
   ├─ Gets hashed password from database
   ├─ Uses PasswordEncoder (BCrypt)
   └─ Compares: passwordEncoder.matches(inputPassword, dbPassword)
   ↓
6. If passwords match:
   ✅ Returns authenticated Authentication object
   
   If passwords don't match:
   ❌ Throws BadCredentialsException
```

**MERN Equivalent (Manual Process):**
```javascript
// In MERN, YOU do all of this manually:

// Step 1: Find user
const user = await User.findOne({ username });

// Step 2: Check if user exists
if (!user) {
    throw new Error('User not found');
}

// Step 3: Compare passwords
const isValid = await bcrypt.compare(inputPassword, user.password);

// Step 4: Handle result
if (!isValid) {
    throw new Error('Bad credentials');
}

// If we reach here, authentication succeeded
return user;
```

**🔴 KEY DIFFERENCE:**

| Aspect | MERN | Spring Boot |
|--------|------|-------------|
| **User Loading** | Manual: `User.findOne()` | Auto: `UserDetailsService.loadUserByUsername()` |
| **Password Check** | Manual: `bcrypt.compare()` | Auto: `PasswordEncoder.matches()` |
| **Error Handling** | Manual try-catch | Auto: Spring Security exceptions |
| **Authentication State** | Store in session/JWT | Stored in `Authentication` object |

---

## 🔍 **DEEP DIVE: Spring Security Authentication Flow**

### **The Players:**

1. **AuthenticationManager** - Coordinates authentication
2. **AuthenticationProvider** - Does the actual authentication
3. **UserDetailsService** - Loads user from database
4. **PasswordEncoder** - Hashes and compares passwords

**📁 FILE: `SecurityConfig.java` - Where They're Wired Together**

```java
@Configuration
@EnableMethodSecurity
public class SecurityConfig {

    @Autowired
    private final PasswordEncoder passwordEncoder;

    @Autowired
    private final UserDetailServiceImpl userDetailsServiceImpl;

    // 🔴 SPRING FRAMEWORK BOILERPLATE: Create AuthenticationProvider bean
    @Bean
    public AuthenticationProvider authenticationProvider() {
        DaoAuthenticationProvider authenticationProvider = new DaoAuthenticationProvider();
        
        // Tell it where to find users
        authenticationProvider.setUserDetailsService(userDetailsServiceImpl);
        
        // Tell it how to encode/compare passwords
        authenticationProvider.setPasswordEncoder(passwordEncoder);
        
        return authenticationProvider;
    }

    // 🔴 SPRING FRAMEWORK BOILERPLATE: Create AuthenticationManager bean
    @Bean
    public AuthenticationManager authenticationManager(
        AuthenticationConfiguration config
    ) throws Exception {
        return config.getAuthenticationManager();
    }
}
```

**What This Does:**

1. **AuthenticationProvider** knows to use:
   - `userDetailsServiceImpl` to load users
   - `passwordEncoder` to check passwords

2. **AuthenticationManager** uses the **AuthenticationProvider**

3. When you call `authenticationManager.authenticate()`, it:
   - Uses **AuthenticationProvider**
   - Which uses **UserDetailsService**
   - Which uses **PasswordEncoder**

**Visual Flow:**

```
authenticationManager.authenticate()
          ↓
    DaoAuthenticationProvider
          ↓
    ┌─────────────────────────────┐
    │ 1. Load user via            │
    │    UserDetailsService       │ → userDetailsServiceImpl.loadUserByUsername()
    └─────────────────────────────┘
          ↓
    ┌─────────────────────────────┐
    │ 2. Compare passwords via    │
    │    PasswordEncoder          │ → passwordEncoder.matches(input, stored)
    └─────────────────────────────┘
          ↓
    If match: Return Authentication ✅
    If no match: Throw BadCredentialsException ❌
```

---

## 📁 **FILE: `UserDetailServiceImpl.java` - The User Loader**

```java
@Component  // ← SPRING FRAMEWORK BOILERPLATE
@AllArgsConstructor
@Data
public class UserDetailServiceImpl implements UserDetailsService {  // ← SPRING SECURITY CONTRACT

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;

    // 🔴 SPRING SECURITY REQUIREMENT: Must implement this method
    @Override
    public UserDetails loadUserByUsername(String username) 
        throws UsernameNotFoundException {
        
        // 🟢 YOUR BUSINESS LOGIC: Query database
        UserInfo user = userRepository.findByUsername(username);
        
        // 🟢 YOUR BUSINESS LOGIC: Check if user exists
        if(user == null){
            throw new UsernameNotFoundException("could not found the user !!");
        }
        
        // 🔴 SPRING SECURITY REQUIREMENT: Return UserDetails
        return new CustomUserDetails(user);
    }
}
```

**What's Happening:**

1. **Spring calls this method** during `authenticationManager.authenticate()`
2. **You query the database** to find the user
3. **You return a `UserDetails` object** (Spring Security format)

**MERN Equivalent:**
```javascript
// In Passport.js (authentication library for Express):
passport.use(new LocalStrategy(
    async (username, password, done) => {
        try {
            // Find user (equivalent to loadUserByUsername)
            const user = await User.findOne({ username });
            
            if (!user) {
                return done(null, false, { message: 'User not found' });
            }
            
            // Password verification happens separately
            return done(null, user);
            
        } catch (error) {
            return done(error);
        }
    }
));
```

---

## 📁 **FILE: `CustomUserDetails.java` - Spring Security Adapter**

This class adapts YOUR `UserInfo` entity to Spring Security's `UserDetails` interface.

```java
// 🔴 SPRING SECURITY REQUIREMENT: Must implement UserDetails interface
public class CustomUserDetails extends UserInfo implements UserDetails {

    private String username;
    private String password;
    Collection<? extends GrantedAuthority> authorities;

    // 🟢 YOUR BUSINESS LOGIC: Constructor converts UserInfo → UserDetails
    public CustomUserDetails(UserInfo byUsername) {
        this.username = byUsername.getUsername();
        this.password = byUsername.getPassword();
        
        // Convert roles to Spring Security authorities
        List<GrantedAuthority> auths = new ArrayList<>();
        for(UserRole role : byUsername.getRoles()){
            auths.add(new SimpleGrantedAuthority(role.getName().toUpperCase()));
        }
        this.authorities = auths;
    }

    // 🔴 SPRING SECURITY REQUIREMENT: Implement these methods
    
    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return authorities;  // Roles/permissions
    }

    @Override
    public String getPassword() {
        return password;  // Hashed password
    }

    @Override
    public String getUsername() {
        return username;
    }

    // These return true for simplicity (you can add custom logic)
    @Override
    public boolean isAccountNonExpired() {
        return true;  // Account hasn't expired
    }

    @Override
    public boolean isAccountNonLocked() {
        return true;  // Account isn't locked
    }

    @Override
    public boolean isCredentialsNonExpired() {
        return true;  // Password hasn't expired
    }

    @Override
    public boolean isEnabled() {
        return true;  // Account is active
    }
}
```

**Why This Exists:**

Spring Security needs a **standard format** for users. The `UserDetails` interface is that format.

**Your `UserInfo` entity has:**
- `userId`, `username`, `password`, `roles`

**Spring Security expects:**
- `getUsername()`, `getPassword()`, `getAuthorities()`
- `isAccountNonExpired()`, `isAccountNonLocked()`, etc.

`CustomUserDetails` **bridges the gap** between your database model and Spring Security's requirements.

**MERN Equivalent:**
```javascript
// In MERN, you don't need this adapter layer
// You work directly with your User model:

const user = await User.findOne({ username });
req.user = user;  // Just attach the user object
```

**🔴 KEY INSIGHT:**

**MERN:** Flexible - you define what a "user" looks like  
**Spring Boot:** Structured - you must conform to `UserDetails` interface

This is the **"abstract feeling"** you mentioned - Spring Security has a **contract** you must follow.

---

## 🔐 **PASSWORD ENCODING DEEP DIVE**

### **Where PasswordEncoder Comes From:**

**📁 FILE: `UserConfig.java`**

```java
@Configuration  // ← SPRING FRAMEWORK BOILERPLATE: Config class
public class UserConfig {

    @Bean  // ← SPRING FRAMEWORK BOILERPLATE: Register as bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();  // 🟢 YOUR CHOICE: BCrypt algorithm
    }
}
```

**What This Does:**

1. Creates a `BCryptPasswordEncoder` instance
2. Spring manages this as a **singleton bean**
3. Injects it wherever you use `@Autowired PasswordEncoder`

**Used In:**

1. **Signup** - Hash password before saving:
   ```java
   userInfoDto.setPassword(passwordEncoder.encode(userInfoDto.getPassword()));
   ```

2. **Login** - Compare passwords (automatically by AuthenticationProvider):
   ```java
   passwordEncoder.matches(inputPassword, storedHashedPassword)
   ```

**MERN Equivalent:**
```javascript
const bcrypt = require('bcrypt');

// Signup: Hash password
const hashedPassword = await bcrypt.hash(password, 10);

// Login: Compare password
const isValid = await bcrypt.compare(inputPassword, user.password);
```

**BCrypt Example:**

```java
// Input: "SecurePass123!"
// Output: "$2a$10$N9qo8uLOickgx2ZMRZoMye.IDB0BPBc0DSj0J8BF8Oqv5gqL7Q9E6"

// Same input always produces DIFFERENT output (salt is random)
// But all outputs validate correctly:
passwordEncoder.matches("SecurePass123!", hash1) // true
passwordEncoder.matches("SecurePass123!", hash2) // true
passwordEncoder.matches("WrongPassword!", hash1) // false
```

---

## 🎯 **PHASE 3: AUTHENTICATION SUCCESS - TOKEN GENERATION**

Once authentication succeeds, the flow is **identical to signup**:

```java
if(authentication.isAuthenticated()){
    // Step 1: Create refresh token (30 days)
    RefreshToken refreshToken = 
        refreshTokenService.createRefreshToken(authRequestDTO.getUsername());
    
    // Step 2: Generate JWT access token (24 hours)
    String accessToken = jwtService.GenerateToken(authRequestDTO.getUsername());
    
    // Step 3: Return both tokens
    return new ResponseEntity<>(
        JwtResponseDTO.builder()
            .accessToken(accessToken)
            .token(refreshToken.getToken())
            .build(), 
        HttpStatus.OK
    );
}
```

**Response:**
```json
{
  "accessToken": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJqb2huX2RvZSIsImlhdCI6MTcwNjU0NjQwMCwiZXhwIjoxNzA2NjMyODAwfQ.signature",
  "token": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## 📊 **COMPLETE LOGIN FLOW SUMMARY**

```
1. POST /auth/v1/login with username + password
   ↓
2. TokenController.AuthenticateAndGetToken() receives request
   ↓
3. authenticationManager.authenticate() called
   ↓
4. Spring Security Process:
   ├─ DaoAuthenticationProvider invoked
   ├─ UserDetailServiceImpl.loadUserByUsername() called
   │  ├─ userRepository.findByUsername("john_doe")
   │  └─ Returns CustomUserDetails(user)
   ├─ PasswordEncoder.matches() called
   │  ├─ Compares input password with stored hash
   │  └─ Returns true/false
   └─ If match: Returns Authentication object ✅
      If no match: Throws BadCredentialsException ❌
   ↓
5. If authenticated:
   ├─ RefreshTokenService.createRefreshToken()
   │  ├─ Generate UUID token
   │  ├─ Set expiry (30 days)
   │  └─ Save to database
   ├─ JwtService.GenerateToken()
   │  ├─ Create JWT with username
   │  ├─ Sign with HMAC-SHA256
   │  └─ Set expiry (24 hours)
   └─ Return JwtResponseDTO with both tokens
   ↓
6. Client receives tokens and stores them
```

---

# 🔄 **PART B: REFRESH TOKEN FLOW**

## 📨 **When a User's Access Token Expires**

**Scenario:**
- User logged in yesterday (got access token + refresh token)
- Access token expires after 24 hours
- Refresh token expires after 30 days
- User needs a **new access token** without logging in again

**Request:**
```bash
POST http://localhost:9898/auth/v1/refreshToken
Content-Type: application/json

{
  "token": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## 🎯 **REFRESH TOKEN FLOW - STEP BY STEP**

### **📁 FILE: `TokenController.java`**

```java
@PostMapping("auth/v1/refreshToken")  // ← SPRING FRAMEWORK: Route mapping
public JwtResponseDTO refreshToken(
    @RequestBody RefreshTokenRequestDTO refreshTokenRequestDTO
){
    // 🟢 YOUR BUSINESS LOGIC (using Java Streams)
    
    return refreshTokenService.findByToken(refreshTokenRequestDTO.getToken())
        .map(refreshTokenService::verifyExpiration)
        .map(RefreshToken::getUserInfo)
        .map(userInfo -> {
            String accessToken = jwtService.GenerateToken(userInfo.getUsername());
            return JwtResponseDTO.builder()
                .accessToken(accessToken)
                .token(refreshTokenRequestDTO.getToken())
                .build();
        })
        .orElseThrow(() -> new RuntimeException("Refresh Token is not in DB..!!"));
}
```

**🤯 WHAT IS THIS SYNTAX?**

This is **Java Streams** (functional programming style). Let me break it down:

### **Traditional Imperative Way (Like MERN):**

```java
public JwtResponseDTO refreshToken(RefreshTokenRequestDTO dto) {
    // Step 1: Find token in database
    Optional<RefreshToken> optionalToken = refreshTokenService.findByToken(dto.getToken());
    
    if (!optionalToken.isPresent()) {
        throw new RuntimeException("Refresh Token is not in DB..!!");
    }
    
    RefreshToken refreshToken = optionalToken.get();
    
    // Step 2: Verify expiration
    RefreshToken validToken = refreshTokenService.verifyExpiration(refreshToken);
    
    // Step 3: Get user info
    UserInfo userInfo = validToken.getUserInfo();
    
    // Step 4: Generate new access token
    String accessToken = jwtService.GenerateToken(userInfo.getUsername());
    
    // Step 5: Return response
    return JwtResponseDTO.builder()
        .accessToken(accessToken)
        .token(dto.getToken())
        .build();
}
```

**MERN Equivalent:**
```javascript
router.post('/auth/v1/refreshToken', async (req, res) => {
    try {
        const { token } = req.body;
        
        // Step 1: Find token
        const refreshToken = await RefreshToken.findOne({ token });
        
        if (!refreshToken) {
            return res.status(400).json({ message: 'Refresh Token is not in DB' });
        }
        
        // Step 2: Check expiration
        if (refreshToken.expiryDate < new Date()) {
            await RefreshToken.deleteOne({ token });
            return res.status(401).json({ message: 'Refresh Token expired' });
        }
        
        // Step 3: Get user
        const user = await User.findById(refreshToken.userId);
        
        // Step 4: Generate new access token
        const accessToken = jwt.sign(
            { sub: user.username },
            process.env.JWT_SECRET,
            { expiresIn: '24h' }
        );
        
        // Step 5: Return tokens
        return res.json({ accessToken, token });
        
    } catch (error) {
        return res.status(500).json({ message: 'Error refreshing token' });
    }
});
```

---

### **🔍 UNDERSTANDING THE STREAM SYNTAX**

Let's break down the Java Streams version:

```java
return refreshTokenService.findByToken(refreshTokenRequestDTO.getToken())
    // Returns: Optional<RefreshToken>
    
    .map(refreshTokenService::verifyExpiration)
    // If token exists:
    //   - Calls: refreshTokenService.verifyExpiration(token)
    //   - Checks if expired, throws exception if yes
    //   - Returns: Optional<RefreshToken> (still wrapped)
    
    .map(RefreshToken::getUserInfo)
    // If token valid:
    //   - Calls: token.getUserInfo()
    //   - Returns: Optional<UserInfo>
    
    .map(userInfo -> {
        String accessToken = jwtService.GenerateToken(userInfo.getUsername());
        return JwtResponseDTO.builder()
            .accessToken(accessToken)
            .token(refreshTokenRequestDTO.getToken())
            .build();
    })
    // If userInfo exists:
    //   - Generates new JWT
    //   - Builds response DTO
    //   - Returns: Optional<JwtResponseDTO>
    
    .orElseThrow(() -> new RuntimeException("Refresh Token is not in DB..!!"));
    // If any step returns empty Optional:
    //   - Throws exception
```

**Visualization:**

```
Optional<RefreshToken>
        ↓ .map(verifyExpiration)
Optional<RefreshToken> (validated)
        ↓ .map(getUserInfo)
Optional<UserInfo>
        ↓ .map(generate token + build DTO)
Optional<JwtResponseDTO>
        ↓ .orElseThrow(...)
JwtResponseDTO (or exception)
```

**🔴 KEY CONCEPT: `Optional<T>`**

`Optional` is Java's way of handling **nullable values**:

```java
// Without Optional (old Java way):
RefreshToken token = repository.findByToken("abc");
if (token == null) {
    throw new RuntimeException("Not found");
}
// Use token...

// With Optional (modern Java):
Optional<RefreshToken> token = repository.findByToken("abc");
token.orElseThrow(() -> new RuntimeException("Not found"));
```

**MERN Equivalent:**

JavaScript doesn't have `Optional`, you just check for `null`/`undefined`:

```javascript
const token = await RefreshToken.findOne({ token: 'abc' });
if (!token) {
    throw new Error('Not found');
}
```

---

### **📁 FILE: `RefreshTokenService.verifyExpiration()`**

```java
public RefreshToken verifyExpiration(RefreshToken token){
    // 🟢 YOUR BUSINESS LOGIC: Check if expired
    if(token.getExpiryDate().compareTo(Instant.now()) < 0){
        // Token expired - delete it from database
        refreshTokenRepository.delete(token);
        throw new RuntimeException(
            token.getToken() + " RefreshToken expired. Please make a new login!"
        );
    }
    
    // Token still valid
    return token;
}
```

**What Happens:**

1. **Compare expiry date** with current time
2. If expired:
   - Delete token from database
   - Throw exception (forces user to login again)
3. If valid:
   - Return the token (continue processing)

**MERN Equivalent:**
```javascript
const verifyExpiration = async (token) => {
    if (token.expiryDate < new Date()) {
        // Token expired
        await RefreshToken.deleteOne({ _id: token._id });
        throw new Error('RefreshToken expired. Please make a new login!');
    }
    
    return token;
};
```

---

### **📁 FILE: `RefreshToken.java` - Entity Structure**

```java
@Entity  // ← SPRING FRAMEWORK BOILERPLATE: Database entity
@Data  // ← LOMBOK BOILERPLATE
@AllArgsConstructor
@NoArgsConstructor
@Builder
@Table(name = "tokens")  // ← Maps to "tokens" table
public class RefreshToken {

    @Id  // ← SPRING FRAMEWORK BOILERPLATE: Primary key
    @GeneratedValue(strategy = GenerationType.UUID)  // Auto-generate UUID
    private String id;

    private String token;  // The actual refresh token string
    private Instant expiryDate;  // When it expires

    @OneToOne(fetch = FetchType.EAGER)  // ← SPRING FRAMEWORK: One-to-One relationship
    @JoinColumn(name = "id", referencedColumnName = "user_id")
    private UserInfo userInfo;  // Associated user
}
```

**Database Structure:**

```sql
CREATE TABLE tokens (
    id VARCHAR(36) PRIMARY KEY,              -- UUID
    token VARCHAR(36),                       -- Refresh token UUID
    expiry_date TIMESTAMP,                   -- Expiration timestamp
    user_id VARCHAR(255),                    -- Foreign key to users.user_id
    FOREIGN KEY (id) REFERENCES users(user_id)
);
```

**Example Record:**

```
id:          "123e4567-e89b-12d3-a456-426614174000"
token:       "550e8400-e29b-41d4-a716-446655440000"
expiry_date: "2025-02-28 13:50:00"
user_id:     "john123" (references users.user_id)
```

**Relationship:**

```
users table                  tokens table
+-----------+               +-----------+
| user_id   | ←─── id ──── | id        |
| john123   |               | john123   | (same as user_id)
| username  |               | token     |
| password  |               | expiry_   |
+-----------+               +-----------+
```

**🔴 NOTE:** There's a mistake in your code:

```java
@JoinColumn(name = "id", referencedColumnName = "user_id")
```

This should probably be:
```java
@JoinColumn(name = "user_id", referencedColumnName = "user_id")
```

Because you want a separate `user_id` column in the `tokens` table, not reusing the `id` column.

**MERN Equivalent:**

```javascript
const refreshTokenSchema = new mongoose.Schema({
    token: { type: String, required: true, unique: true },
    expiryDate: { type: Date, required: true },
    userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true }
});

const RefreshToken = mongoose.model('RefreshToken', refreshTokenSchema);
```

---

## 📊 **COMPLETE REFRESH TOKEN FLOW SUMMARY**

```
1. POST /auth/v1/refreshToken with refresh token
   ↓
2. TokenController.refreshToken() receives request
   ↓
3. RefreshTokenService.findByToken()
   ├─ Query database: SELECT * FROM tokens WHERE token = ?
   └─ Returns: Optional<RefreshToken>
   ↓
4. If token found:
   ├─ RefreshTokenService.verifyExpiration()
   │  ├─ Compare: token.expiryDate vs current time
   │  ├─ If expired: Delete token + throw exception ❌
   │  └─ If valid: Return token ✅
   ├─ RefreshToken.getUserInfo()
   │  └─ Get associated user from database
   ├─ JwtService.GenerateToken()
   │  ├─ Create new JWT with username
   │  ├─ Sign with secret key
   │  └─ Set 24-hour expiration
   └─ Return JwtResponseDTO
      ├─ accessToken: New JWT
      └─ token: Same refresh token (reused)
   ↓
5. If token not found or expired:
   └─ Throw RuntimeException ❌
   
6. Client receives new access token
   ├─ Stores new access token
   └─ Keeps using same refresh token
```

---

## 🔐 **TOKEN LIFECYCLE VISUALIZATION**

```
Day 0: User Logs In
├─ Access Token (24h)  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━→ Expires Day 1
└─ Refresh Token (30d) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━→ Expires Day 30

Day 1: Access Token Expires
├─ Client uses Refresh Token to get new Access Token
├─ New Access Token (24h) ━━━━━━━━━━━━━━━━━━━━━━━━━→ Expires Day 2
└─ Same Refresh Token (still valid)

Day 2, 3, 4... User keeps refreshing
├─ Each day: New Access Token via Refresh Token
└─ Refresh Token still valid

Day 30: Refresh Token Expires
├─ Client tries to refresh
├─ Server: "Refresh Token expired"
└─ User must login again (full authentication)
```

---

## 🆚 **COMPARISON: LOGIN vs REFRESH TOKEN**

| Aspect | Login | Refresh Token |
|--------|-------|---------------|
| **Credentials Required** | Username + Password | Only refresh token |
| **Password Verification** | Yes (BCrypt compare) | No |
| **Database Queries** | Find user + verify password | Find token + verify expiry |
| **New Refresh Token** | Yes (creates new one) | No (reuses existing) |
| **New Access Token** | Yes | Yes |
| **If Token Expired** | N/A | Must login again |
| **Security Level** | High (full credentials) | Medium (token-based) |

---

## 🔴 **BOILERPLATE vs YOUR CODE - REFRESH TOKEN**

### **🔴 SPRING FRAMEWORK BOILERPLATE:**

1. `@PostMapping` annotation
2. `@RequestBody` auto-parsing
3. `Optional<T>` return type from repository
4. `.map()` and `.orElseThrow()` stream operations
5. `@Entity`, `@Id`, `@OneToOne` annotations
6. `CrudRepository.findBy...()` method inheritance

### **🟢 YOUR BUSINESS LOGIC:**

1. Token expiration logic
2. Token deletion when expired
3. JWT generation with username
4. Refresh token reuse decision
5. Error messages
6. 30-day expiration time
7. Database schema design

---

## 🎓 **WHY THIS DESIGN?**

### **1. Security Benefits:**

**Two-Token System:**
- **Access Token** (short-lived): Included in every request
- **Refresh Token** (long-lived): Stored securely, rarely sent

**Why?**
- If access token is stolen, expires in 24 hours
- Refresh token rarely transmitted (less exposure)
- Refresh token can be revoked (deleted from database)

**MERN Equivalent:**

Many MERN apps use the same pattern:
```javascript
// Store in localStorage or httpOnly cookie
{
  accessToken: "short-lived-jwt",
  refreshToken: "long-lived-uuid"
}
```

### **2. Java Streams vs Imperative:**

**Streams (Functional):**
```java
repository.findByToken(token)
    .map(this::validate)
    .map(Token::getUser)
    .orElseThrow();
```

**Advantages:**
- More concise
- Handles nulls automatically
- Easier to read (once you understand it)

**Imperative (Traditional):**
```java
Token token = repository.findByToken(tokenStr);
if (token == null) throw new Exception();
token = validate(token);
User user = token.getUser();
```

**Advantages:**
- More explicit
- Easier for beginners
- Step-by-step clarity

**MERN Always Uses Imperative:**
```javascript
const token = await findByToken(tokenStr);
if (!token) throw new Error();
validateToken(token);
const user = token.user;
```

### **3. Optional vs Null Checks:**

**Java:**
```java
Optional<User> user = repository.findByUsername(username);
user.orElseThrow(() -> new UserNotFoundException());
```

**JavaScript:**
```javascript
const user = await User.findOne({ username });
if (!user) throw new UserNotFoundException();
```

Both achieve the same goal, different syntax!

---

## 🚀 **NEXT STEP: PROTECTED ENDPOINT FLOW**

Now that you understand login and refresh token, the final piece is:

**How does a protected endpoint validate the JWT?**

For example:
```bash
GET http://localhost:9898/api/profile
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...
```

In the next document, I'll explain:
1. How `JwtAuthFilter` intercepts this request
2. How it extracts and validates the JWT
3. How it loads the user from the token
4. How Spring Security stores authentication
5. How your controller accesses the authenticated user

**Ready for the protected endpoint flow?** 🛡️
