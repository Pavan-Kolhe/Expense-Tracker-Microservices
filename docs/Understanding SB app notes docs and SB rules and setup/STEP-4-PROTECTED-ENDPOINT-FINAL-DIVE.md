# 🛡️ STEP 4: PROTECTED ENDPOINT & JWT VALIDATION - FINAL DEEP DIVE

## 📨 **THE PROTECTED ENDPOINT SCENARIO**

Let's say you add a protected endpoint to your application:

```java
@RestController
@RequestMapping("/api")
public class UserController {
    
    @GetMapping("/profile")
    public ResponseEntity<UserProfile> getProfile() {
        // Only authenticated users can access this
        return ResponseEntity.ok(userProfile);
    }
    
    @PreAuthorize("hasRole('ADMIN')")
    @GetMapping("/admin/users")
    public ResponseEntity<List<User>> getAllUsers() {
        // Only ADMIN role can access this
        return ResponseEntity.ok(users);
    }
}
```

**When a client makes this request:**

```bash
GET http://localhost:9898/api/profile
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJqb2huX2RvZSIsImlhdCI6MTcwNjU0NjQwMCwiZXhwIjoxNzA2NjMyODAwfQ.signature
```

---

## 🎯 **COMPLETE REQUEST FLOW FOR PROTECTED ENDPOINT**

### **PHASE 1: REQUEST ARRIVAL**

```
1. HTTP Request → Tomcat (Port 9898)
   ↓
2. DispatcherServlet receives request
   ↓
3. Spring Security Filter Chain activates
   ↓
   ┌────────────────────────────────────┐
   │  THIS IS WHERE THE MAGIC HAPPENS   │
   └────────────────────────────────────┘
```

---

## 🔥 **PHASE 2: JWT AUTH FILTER - THE GUARDIAN**

### **📁 FILE: `JwtAuthFilter.java` - LINE BY LINE BREAKDOWN**

Let me show you EXACTLY what happens in this filter:

```java
@Component  // ← SPRING FRAMEWORK BOILERPLATE: Makes this a Spring bean
@AllArgsConstructor  // ← LOMBOK BOILERPLATE: Generates constructor
@Data  // ← LOMBOK BOILERPLATE: Generates getters/setters
public class JwtAuthFilter extends OncePerRequestFilter {  // ← SPRING FRAMEWORK BOILERPLATE
    // OncePerRequestFilter ensures this runs ONCE per request
    
    @Autowired  // ← SPRING FRAMEWORK BOILERPLATE: DI
    private final JwtService jwtService;
    
    @Autowired
    private final UserDetailServiceImpl userDetailsService;

    @Override  // ← SPRING FRAMEWORK REQUIREMENT: Must override this method
    protected void doFilterInternal(
        HttpServletRequest request,   // ← SPRING FRAMEWORK: The HTTP request
        HttpServletResponse response,  // ← SPRING FRAMEWORK: The HTTP response
        FilterChain filterChain        // ← SPRING FRAMEWORK: Chain of filters
    ) throws ServletException, IOException {
        
        // ═══════════════════════════════════════════════════════════
        // 🟢 YOUR BUSINESS LOGIC STARTS HERE
        // ═══════════════════════════════════════════════════════════
        
        // STEP 1: Extract Authorization header
        String authHeader = request.getHeader("Authorization");
        // Example: "Bearer eyJhbGciOiJIUzI1NiJ9..."
        
        String token = null;
        String username = null;
        
        // STEP 2: Check if header exists and starts with "Bearer "
        if(authHeader != null && authHeader.startsWith("Bearer ")){
            // Extract token (remove "Bearer " prefix - 7 characters)
            token = authHeader.substring(7);
            // token = "eyJhbGciOiJIUzI1NiJ9..."
            
            // STEP 3: Extract username from JWT
            username = jwtService.extractUsername(token);
            // username = "john_doe" (from JWT's "sub" claim)
        }

        // STEP 4: Validate token and authenticate user
        // Check if:
        // 1. We extracted a username (token was present)
        // 2. User is NOT already authenticated in SecurityContext
        if(username != null && SecurityContextHolder.getContext().getAuthentication() == null){
            
            // STEP 5: Load user details from database
            UserDetails userDetails = userDetailsService.loadUserByUsername(username);
            // This queries: SELECT * FROM users WHERE username = 'john_doe'
            
            // STEP 6: Validate JWT token
            if(jwtService.validateToken(token, userDetails)){
                // Token is valid! Create authentication object
                
                // STEP 7: Create Spring Security authentication token
                UsernamePasswordAuthenticationToken authenticationToken = 
                    new UsernamePasswordAuthenticationToken(
                        userDetails,           // Principal (the user)
                        null,                  // Credentials (null after authentication)
                        userDetails.getAuthorities()  // Roles/permissions
                    );
                
                // STEP 8: Set additional request details
                authenticationToken.setDetails(
                    new WebAuthenticationDetailsSource().buildDetails(request)
                );
                
                // STEP 9: Store authentication in SecurityContext
                // THIS IS THE KEY STEP - Now user is authenticated!
                SecurityContextHolder.getContext().setAuthentication(authenticationToken);
                
                // 🎉 User is now authenticated for this request!
            }
        }
        
        // ═══════════════════════════════════════════════════════════
        // 🟢 YOUR BUSINESS LOGIC ENDS HERE
        // ═══════════════════════════════════════════════════════════
        
        // STEP 10: Continue to next filter (or controller if this is the last filter)
        filterChain.doFilter(request, response);  // ← SPRING FRAMEWORK REQUIREMENT
    }
}
```

---

### **🔍 DEEP DIVE: What Each Step Does**

#### **STEP 1-2: Extract JWT Token**

```java
String authHeader = request.getHeader("Authorization");
// Input:  "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJqb2huX2RvZSIsImlhdCI6MTcwNjU0NjQwMCwiZXhwIjoxNzA2NjMyODAwfQ.signature"

if(authHeader != null && authHeader.startsWith("Bearer ")){
    token = authHeader.substring(7);
    // Output: "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJqb2huX2RvZSIsImlhdCI6MTcwNjU0NjQwMCwiZXhwIjoxNzA2NjMyODAwfQ.signature"
}
```

**MERN Equivalent:**
```javascript
const authHeader = req.headers.authorization;

let token = null;
if (authHeader && authHeader.startsWith('Bearer ')) {
    token = authHeader.substring(7);
}
```

**Why "Bearer"?**
- Standard OAuth 2.0 / RFC 6750 format
- Indicates token-based authentication
- "Bearer" means "whoever bears/holds this token"

---

#### **STEP 3: Extract Username from JWT**

```java
username = jwtService.extractUsername(token);
```

**What `jwtService.extractUsername()` Does:**

**📁 FILE: `JwtService.java`**

```java
public String extractUsername(String token) {
    return extractClaim(token, Claims::getSubject);
    // Extracts the "sub" (subject) claim from JWT
}

public <T> T extractClaim(String token, Function<Claims, T> claimsResolver) {
    try {
        // Parse JWT and extract all claims
        final Claims claims = extractAllClaims(token);
        
        // Apply the resolver function (get username)
        return claimsResolver.apply(claims);
        
    } catch (ExpiredJwtException e) {
        throw new RuntimeException("Token expired", e);
    } catch (JwtException e) {
        throw new RuntimeException("Invalid token", e);
    }
}

private Claims extractAllClaims(String token) {
    return Jwts
        .parser()                          // Create JWT parser
        .setSigningKey(getSignKey())       // Set secret key for verification
        .build()                           // Build the parser
        .parseClaimsJws(token)             // Parse and verify JWT
        .getBody();                        // Extract claims (payload)
}
```

**What Happens:**

1. **JWT Structure:**
   ```
   eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJqb2huX2RvZSIsImlhdCI6MTcwNjU0NjQwMCwiZXhwIjoxNzA2NjMyODAwfQ.signature
   
   Header              Payload                                          Signature
   ```

2. **Parsing:**
   ```json
   {
     "alg": "HS256",
     "typ": "JWT"
   }
   {
     "sub": "john_doe",      ← Username is here!
     "iat": 1706546400,      ← Issued at timestamp
     "exp": 1706632800       ← Expiration timestamp
   }
   ```

3. **Extraction:**
   - `Claims::getSubject` extracts `"sub"` field
   - Returns `"john_doe"`

**MERN Equivalent:**
```javascript
const jwt = require('jsonwebtoken');

const extractUsername = (token) => {
    try {
        const decoded = jwt.verify(token, process.env.JWT_SECRET);
        return decoded.sub;  // "john_doe"
    } catch (error) {
        throw new Error('Invalid token');
    }
};
```

---

#### **STEP 4: Check Authentication Status**

```java
if(username != null && SecurityContextHolder.getContext().getAuthentication() == null)
```

**What This Checks:**

1. **`username != null`**
   - Did we successfully extract a username from JWT?
   - If null, no token was provided (public endpoint)

2. **`SecurityContextHolder.getContext().getAuthentication() == null`**
   - Is the user NOT already authenticated in this request?
   - Prevents re-authentication on same request

**🔴 KEY CONCEPT: SecurityContextHolder**

`SecurityContextHolder` is Spring Security's way of storing authentication info for the current thread/request.

```java
// Static class that holds security context
SecurityContextHolder
    ├─ getContext()  // Returns SecurityContext for current thread
    └─ SecurityContext
        ├─ getAuthentication()  // Get current authentication
        └─ setAuthentication()  // Set authentication
```

**MERN Equivalent:**
```javascript
// In Express, you store authenticated user on request object:
if (token && !req.user) {
    // Not already authenticated
}
```

**Thread-Local Storage:**

Spring uses **ThreadLocal** to store authentication:
- Each HTTP request runs on a separate thread
- Each thread has its own `SecurityContext`
- No conflicts between concurrent requests

```
Request 1 (Thread A) → SecurityContext A → User: john_doe
Request 2 (Thread B) → SecurityContext B → User: jane_doe
Request 3 (Thread C) → SecurityContext C → User: admin
```

---

#### **STEP 5: Load User from Database**

```java
UserDetails userDetails = userDetailsService.loadUserByUsername(username);
```

**This calls YOUR implementation:**

**📁 FILE: `UserDetailServiceImpl.java`**

```java
@Override
public UserDetails loadUserByUsername(String username) 
    throws UsernameNotFoundException {
    
    // Query database
    UserInfo user = userRepository.findByUsername(username);
    
    if(user == null){
        throw new UsernameNotFoundException("could not found the user !!");
    }
    
    // Convert to Spring Security format
    return new CustomUserDetails(user);
}
```

**What Gets Loaded:**

```sql
SELECT * FROM users WHERE username = 'john_doe'

Result:
user_id: "john123"
username: "john_doe"
password: "$2a$10$N9qo8uLOickgx2ZMRZoMye..."
roles: [ROLE_USER, ROLE_ADMIN]  (from users_roles join table)
```

**Why Load User Again?**

You might think: "We already know the username from JWT, why query database?"

**Reasons:**

1. **Verify user still exists** (account not deleted)
2. **Get latest roles/permissions** (may have changed since JWT issued)
3. **Get account status** (locked, expired, enabled)
4. **Security best practice** (validate token against current state)

**MERN Equivalent:**
```javascript
// In Express middleware
const user = await User.findOne({ username }).populate('roles');

if (!user) {
    throw new Error('User not found');
}

req.user = user;  // Attach to request
```

---

#### **STEP 6: Validate JWT Token**

```java
if(jwtService.validateToken(token, userDetails))
```

**📁 FILE: `JwtService.java`**

```java
public Boolean validateToken(String token, UserDetails userDetails) {
    try {
        // Extract username from token
        final String username = extractUsername(token);
        
        // Check two things:
        // 1. Username in token matches user from database
        // 2. Token is not expired
        return (username.equals(userDetails.getUsername()) 
                && !isTokenExpired(token));
        
    } catch (ExpiredJwtException e) {
        System.out.println("Token expired: {}"+ e.getMessage());
        return false;
    } catch (JwtException e) {
        System.out.println("Invalid token: {}"+ e.getMessage());
        return false;
    }
}

private Boolean isTokenExpired(String token) {
    return extractExpiration(token).before(new Date());
}

public Date extractExpiration(String token) {
    return extractClaim(token, Claims::getExpiration);
}
```

**Validation Checks:**

1. **Username Match:**
   ```java
   username.equals(userDetails.getUsername())
   // JWT says: "john_doe"
   // Database says: "john_doe"
   // ✅ Match!
   ```

2. **Not Expired:**
   ```java
   !isTokenExpired(token)
   // JWT expiration: 1706632800 (Feb 1, 2024)
   // Current time:    1706546400 (Jan 31, 2024)
   // ✅ Not expired!
   ```

3. **Signature Valid:**
   - Automatically verified in `extractAllClaims()`
   - If signature invalid, `JwtException` thrown

**MERN Equivalent:**
```javascript
const validateToken = (token, user) => {
    try {
        const decoded = jwt.verify(token, process.env.JWT_SECRET);
        
        // Check username matches
        if (decoded.sub !== user.username) {
            return false;
        }
        
        // Check expiration (jwt.verify already does this)
        // If expired, it throws an error
        
        return true;
        
    } catch (error) {
        return false;
    }
};
```

---

#### **STEP 7-9: Create and Store Authentication**

```java
// STEP 7: Create authentication token
UsernamePasswordAuthenticationToken authenticationToken = 
    new UsernamePasswordAuthenticationToken(
        userDetails,                      // Who is authenticated
        null,                             // Credentials (password not needed after auth)
        userDetails.getAuthorities()      // Roles/permissions
    );

// STEP 8: Add request details
authenticationToken.setDetails(
    new WebAuthenticationDetailsSource().buildDetails(request)
);

// STEP 9: Store in SecurityContext
SecurityContextHolder.getContext().setAuthentication(authenticationToken);
```

**What `UsernamePasswordAuthenticationToken` Holds:**

```java
authenticationToken:
    ├─ principal: CustomUserDetails
    │   ├─ username: "john_doe"
    │   ├─ password: "$2a$10$N9qo8uLOickgx2ZMRZoMye..."
    │   └─ authorities: [ROLE_USER, ROLE_ADMIN]
    ├─ credentials: null  (password not stored after authentication)
    ├─ authorities: [ROLE_USER, ROLE_ADMIN]
    └─ details: WebAuthenticationDetails
        ├─ remoteAddress: "192.168.1.100"
        └─ sessionId: null (stateless)
```

**Storing in SecurityContext:**

```java
SecurityContextHolder.getContext().setAuthentication(authenticationToken);
```

**This is THE KEY STEP!**

After this line:
- ✅ User is authenticated for this request
- ✅ Spring Security knows who the user is
- ✅ Authorization checks will pass
- ✅ Controller can access user info

**MERN Equivalent:**
```javascript
// Store user on request object
req.user = {
    username: 'john_doe',
    roles: ['ROLE_USER', 'ROLE_ADMIN'],
    userId: 'john123'
};

// Now any route handler can access req.user
```

---

#### **STEP 10: Continue Filter Chain**

```java
filterChain.doFilter(request, response);
```

**What This Does:**

- Passes request to the **next filter** in the chain
- If this is the last filter, passes to **controller**
- Response flows back through filters in reverse

**Filter Chain Order:**

```
Request
  ↓
SecurityContextPersistenceFilter
  ↓
JwtAuthFilter  ← We are here
  ↓
UsernamePasswordAuthenticationFilter
  ↓
FilterSecurityInterceptor  ← Checks authorization
  ↓
Controller  ← Your @GetMapping("/profile")
  ↓
Response flows back
```

---

## 🎯 **PHASE 3: AUTHORIZATION CHECK**

After `JwtAuthFilter` sets authentication, the request continues to `FilterSecurityInterceptor`.

### **📁 FILE: `SecurityConfig.java` - Authorization Rules**

```java
@Bean
public SecurityFilterChain securityFilterChain(
    HttpSecurity http, 
    JwtAuthFilter jwtAuthFilter
) throws Exception {
    
    return http
        .csrf(AbstractHttpConfigurer::disable)
        .cors(CorsConfigurer::disable)
        
        // 🟢 YOUR AUTHORIZATION RULES
        .authorizeHttpRequests(auth -> auth
            // Public endpoints (no authentication required)
            .requestMatchers(
                "/auth/v1/login", 
                "/auth/v1/refreshToken", 
                "/auth/v1/signup"
            ).permitAll()
            
            // All other endpoints require authentication
            .anyRequest().authenticated()
        )
        
        .sessionManagement(sess -> 
            sess.sessionCreationPolicy(SessionCreationPolicy.STATELESS)
        )
        .httpBasic(Customizer.withDefaults())
        .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class)
        .authenticationProvider(authenticationProvider())
        .build();
}
```

**What `FilterSecurityInterceptor` Does:**

1. **Checks if URL is in `permitAll()` list**
   - If yes: Allow access ✅
   - If no: Continue checking

2. **Checks if URL requires authentication**
   - If `.authenticated()`: Check if user is authenticated
   - If user is authenticated: Allow access ✅
   - If user is NOT authenticated: Return 401 Unauthorized ❌

3. **Checks role-based access (if using `@PreAuthorize`)**
   - We'll cover this next!

**For `/api/profile`:**

```
1. Is /api/profile in permitAll() list? NO
2. Does /api/profile require .authenticated()? YES
3. Is user authenticated? (Check SecurityContextHolder)
   - JwtAuthFilter set authentication? YES ✅
   - User is authenticated!
4. Allow access to controller ✅
```

**MERN Equivalent:**

```javascript
// Public routes (no middleware)
app.post('/auth/v1/login', loginController);

// Protected routes (auth middleware)
app.get('/api/profile', authMiddleware, profileController);

// Auth middleware checks:
const authMiddleware = (req, res, next) => {
    if (!req.user) {
        return res.status(401).json({ message: 'Unauthorized' });
    }
    next();  // User is authenticated, continue
};
```

---

## 🎯 **PHASE 4: CONTROLLER RECEIVES REQUEST**

Finally, the request reaches your controller!

```java
@RestController
@RequestMapping("/api")
public class UserController {
    
    @GetMapping("/profile")
    public ResponseEntity<UserProfile> getProfile() {
        
        // 🔥 HOW TO ACCESS AUTHENTICATED USER
        
        // Method 1: Via SecurityContextHolder
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        String username = authentication.getName();  // "john_doe"
        
        // Method 2: Via method parameter (Spring auto-injects)
        // We'll show this next
        
        UserProfile profile = getUserProfile(username);
        
        return ResponseEntity.ok(profile);
    }
}
```

**Better Way - Using `@AuthenticationPrincipal`:**

```java
@RestController
@RequestMapping("/api")
public class UserController {
    
    @GetMapping("/profile")
    public ResponseEntity<UserProfile> getProfile(
        @AuthenticationPrincipal CustomUserDetails userDetails  // ← Spring auto-injects!
    ) {
        // No need for SecurityContextHolder!
        String username = userDetails.getUsername();
        Collection<? extends GrantedAuthority> roles = userDetails.getAuthorities();
        
        UserProfile profile = new UserProfile(username, roles);
        
        return ResponseEntity.ok(profile);
    }
}
```

**MERN Equivalent:**

```javascript
router.get('/api/profile', authMiddleware, (req, res) => {
    // Access authenticated user
    const username = req.user.username;
    const roles = req.user.roles;
    
    const profile = {
        username,
        roles
    };
    
    return res.json(profile);
});
```

**🔴 KEY DIFFERENCE:**

| Aspect | MERN | Spring Boot |
|--------|------|-------------|
| **User Storage** | `req.user` | `SecurityContextHolder` (thread-local) |
| **Access in Controller** | `req.user` | `@AuthenticationPrincipal` or `SecurityContextHolder` |
| **Type Safety** | None (any object) | Strong typing (`CustomUserDetails`) |

---

## 🔐 **ROLE-BASED AUTHORIZATION**

### **Using `@PreAuthorize`**

```java
@RestController
@RequestMapping("/api")
public class AdminController {
    
    @PreAuthorize("hasRole('ADMIN')")  // ← Only ADMIN role can access
    @GetMapping("/admin/users")
    public ResponseEntity<List<User>> getAllUsers() {
        // This method only executes if user has ADMIN role
        List<User> users = userService.getAllUsers();
        return ResponseEntity.ok(users);
    }
    
    @PreAuthorize("hasAnyRole('ADMIN', 'MODERATOR')")  // ← ADMIN or MODERATOR
    @GetMapping("/admin/reports")
    public ResponseEntity<List<Report>> getReports() {
        // ...
    }
    
    @PreAuthorize("hasRole('ADMIN') and #userId == authentication.principal.userId")
    @DeleteMapping("/users/{userId}")
    public ResponseEntity<Void> deleteUser(@PathVariable String userId) {
        // Only ADMIN can delete, and only their own account
        // ...
    }
}
```

**How `@PreAuthorize` Works:**

1. **JwtAuthFilter** sets authentication in SecurityContext
2. Request reaches controller method
3. **Spring Security AOP** intercepts method call
4. Checks `@PreAuthorize` expression
5. If true: Method executes ✅
6. If false: Throws `AccessDeniedException` → 403 Forbidden ❌

**Expression Examples:**

```java
// Single role
@PreAuthorize("hasRole('ADMIN')")

// Multiple roles (OR)
@PreAuthorize("hasAnyRole('ADMIN', 'MODERATOR')")

// Multiple roles (AND)
@PreAuthorize("hasRole('ADMIN') and hasRole('SUPERUSER')")

// Access user info
@PreAuthorize("#userId == authentication.principal.userId")

// Complex expressions
@PreAuthorize("hasRole('ADMIN') or (#userId == authentication.principal.userId and hasRole('USER'))")
```

**MERN Equivalent:**

```javascript
// Middleware for role checking
const requireRole = (role) => {
    return (req, res, next) => {
        if (!req.user || !req.user.roles.includes(role)) {
            return res.status(403).json({ message: 'Forbidden' });
        }
        next();
    };
};

// Usage
router.get('/admin/users', 
    authMiddleware, 
    requireRole('ADMIN'), 
    getAllUsersController
);
```

---

### **How Roles Are Stored and Checked**

**Database Structure:**

```sql
-- users table
user_id  | username  | password
john123  | john_doe  | $2a$10$...

-- roles table
role_id | name
1       | ADMIN
2       | USER
3       | MODERATOR

-- users_roles table (join table)
user_id  | role_id
john123  | 1        (john_doe is ADMIN)
john123  | 2        (john_doe is USER)
```

**How They're Loaded:**

**📁 FILE: `UserInfo.java`**

```java
@Entity
public class UserInfo {
    @Id
    private String userId;
    private String username;
    private String password;
    
    @ManyToMany(fetch = FetchType.EAGER)  // Load roles immediately
    @JoinTable(
        name = "users_roles",
        joinColumns = @JoinColumn(name = "user_id"),
        inverseJoinColumns = @JoinColumn(name = "role_id")
    )
    private Set<UserRole> roles = new HashSet<>();
}
```

**How They're Converted to Authorities:**

**📁 FILE: `CustomUserDetails.java`**

```java
public CustomUserDetails(UserInfo byUsername) {
    this.username = byUsername.getUsername();
    this.password = byUsername.getPassword();
    
    // Convert UserRole → GrantedAuthority
    List<GrantedAuthority> auths = new ArrayList<>();
    for(UserRole role : byUsername.getRoles()){
        auths.add(new SimpleGrantedAuthority(role.getName().toUpperCase()));
        // "admin" → "ADMIN"
        // Spring Security expects uppercase roles
    }
    this.authorities = auths;
}
```

**Why `GrantedAuthority`?**

Spring Security uses `GrantedAuthority` interface as a contract:

```java
public interface GrantedAuthority {
    String getAuthority();  // Returns role name like "ROLE_ADMIN"
}
```

All security checks depend on this interface:
- `@PreAuthorize("hasRole('ADMIN')")`
- `@Secured("ROLE_ADMIN")`
- `SecurityContextHolder.getContext().getAuthentication().getAuthorities()`

**MERN Equivalent:**

```javascript
// User document
{
    _id: "john123",
    username: "john_doe",
    password: "$2a$10$...",
    roles: ["ADMIN", "USER"]  // Just an array of strings
}

// Check roles
if (user.roles.includes('ADMIN')) {
    // Allow access
}
```

---

## 📊 **COMPLETE PROTECTED ENDPOINT FLOW**

```
1. Client sends request with JWT
   GET /api/profile
   Authorization: Bearer eyJhbGci...
   ↓
2. Tomcat receives request
   ↓
3. DispatcherServlet routes to filter chain
   ↓
4. JwtAuthFilter.doFilterInternal() runs:
   ├─ Extract Authorization header
   ├─ Extract token: "eyJhbGci..."
   ├─ Extract username from JWT: "john_doe"
   ├─ Load user from database:
   │  └─ userRepository.findByUsername("john_doe")
   ├─ Validate JWT token:
   │  ├─ Check signature (HMAC-SHA256)
   │  ├─ Check expiration
   │  └─ Check username matches
   ├─ Create UsernamePasswordAuthenticationToken
   ├─ Store in SecurityContextHolder
   └─ Continue to next filter ✅
   ↓
5. FilterSecurityInterceptor checks authorization:
   ├─ Is /api/profile in permitAll()? NO
   ├─ Does it require .authenticated()? YES
   ├─ Check SecurityContextHolder.getContext().getAuthentication()
   │  └─ Is user authenticated? YES ✅
   ├─ If @PreAuthorize exists, check roles
   └─ Allow access to controller ✅
   ↓
6. UserController.getProfile() executes:
   ├─ Access authenticated user via @AuthenticationPrincipal
   ├─ Execute business logic
   └─ Return response
   ↓
7. Response flows back through filters
   ↓
8. Client receives response
```

---

## 🔴 **WHAT IF JWT IS INVALID?**

### **Scenario 1: No JWT Token**

```bash
GET /api/profile
# No Authorization header
```

**Flow:**

```
JwtAuthFilter:
├─ authHeader = null
├─ token = null
├─ username = null
├─ Skip authentication (username is null)
└─ Continue to next filter

FilterSecurityInterceptor:
├─ Check if authenticated
├─ SecurityContextHolder.getAuthentication() = null ❌
└─ Return 401 Unauthorized
```

**Response:**
```json
HTTP/1.1 401 Unauthorized
{
  "timestamp": "2024-01-30T13:50:00",
  "status": 401,
  "error": "Unauthorized",
  "message": "Full authentication is required to access this resource",
  "path": "/api/profile"
}
```

---

### **Scenario 2: Expired JWT Token**

```bash
GET /api/profile
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...  # Expired token
```

**Flow:**

```
JwtAuthFilter:
├─ Extract token
├─ jwtService.extractUsername(token)
│  └─ Throws ExpiredJwtException ❌
├─ Caught in extractClaim()
├─ Throws RuntimeException("Token expired")
└─ User NOT authenticated

FilterSecurityInterceptor:
├─ Check if authenticated
├─ SecurityContextHolder.getAuthentication() = null ❌
└─ Return 401 Unauthorized
```

---

### **Scenario 3: Invalid Signature**

```bash
GET /api/profile
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...  # Tampered token
```

**Flow:**

```
JwtAuthFilter:
├─ Extract token
├─ jwtService.extractUsername(token)
│  ├─ Jwts.parser().setSigningKey(secret).parseClaimsJws(token)
│  └─ Signature doesn't match → Throws JwtException ❌
├─ Caught in extractClaim()
├─ Throws RuntimeException("Invalid token")
└─ User NOT authenticated
```

---

### **Scenario 4: User Deleted from Database**

```bash
GET /api/profile
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...  # Valid JWT, but user deleted
```

**Flow:**

```
JwtAuthFilter:
├─ Extract token (valid)
├─ Extract username: "john_doe"
├─ userDetailsService.loadUserByUsername("john_doe")
│  ├─ userRepository.findByUsername("john_doe")
│  ├─ Returns null (user deleted)
│  └─ Throws UsernameNotFoundException ❌
├─ Exception propagates
└─ User NOT authenticated
```

**Response:**
```json
HTTP/1.1 401 Unauthorized
{
  "message": "could not found the user !!"
}
```

---

## 🎓 **COMPLETE ARCHITECTURE VISUALIZATION**

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT REQUEST                          │
│    GET /api/profile                                             │
│    Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...                │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                      TOMCAT SERVER (9898)                       │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                     DISPATCHER SERVLET                          │
│           (Spring's Front Controller - Auto-configured)         │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                  SPRING SECURITY FILTER CHAIN                   │
├─────────────────────────────────────────────────────────────────┤
│  1. SecurityContextPersistenceFilter                            │
│     └─ Loads SecurityContext from session (if any)             │
│                                                                 │
│  2. JwtAuthFilter (YOUR CUSTOM FILTER) ⭐                       │
│     ├─ Extract JWT from Authorization header                   │
│     ├─ Extract username from JWT                               │
│     ├─ Load user from database                                 │
│     ├─ Validate JWT (signature, expiration)                    │
│     └─ Store authentication in SecurityContextHolder           │
│                                                                 │
│  3. UsernamePasswordAuthenticationFilter                       │
│     └─ (Skipped for JWT-based auth)                            │
│                                                                 │
│  4. FilterSecurityInterceptor ⭐                                │
│     ├─ Check if URL requires authentication                    │
│     ├─ Check SecurityContextHolder for authentication          │
│     ├─ Check @PreAuthorize annotations                         │
│     └─ If authorized: Continue                                 │
│        If not authorized: Return 401/403                       │
└────────────────────────────┬────────────────────────────────────┘
                             ↓ (If authorized)
┌─────────────────────────────────────────────────────────────────┐
│                       YOUR CONTROLLER                           │
│  @RestController                                                │
│  @GetMapping("/api/profile")                                    │
│  public ResponseEntity<UserProfile> getProfile(                 │
│      @AuthenticationPrincipal CustomUserDetails user            │
│  ) {                                                            │
│      // Access authenticated user directly!                     │
│      return ResponseEntity.ok(userProfile);                     │
│  }                                                              │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                          RESPONSE                               │
│  HTTP/1.1 200 OK                                                │
│  Content-Type: application/json                                 │
│  { "username": "john_doe", "roles": ["ADMIN", "USER"] }         │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🆚 **MERN vs SPRING BOOT: COMPLETE COMPARISON**

### **Authentication Middleware**

**MERN:**
```javascript
const authMiddleware = async (req, res, next) => {
    const authHeader = req.headers.authorization;
    
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
        return res.status(401).json({ message: 'No token provided' });
    }
    
    const token = authHeader.substring(7);
    
    try {
        const decoded = jwt.verify(token, process.env.JWT_SECRET);
        const user = await User.findById(decoded.userId).populate('roles');
        
        if (!user) {
            return res.status(401).json({ message: 'User not found' });
        }
        
        req.user = user;  // Store user on request
        next();
        
    } catch (error) {
        return res.status(401).json({ message: 'Invalid token' });
    }
};

// Usage
app.get('/api/profile', authMiddleware, profileController);
```

**Spring Boot:**
```java
@Component
public class JwtAuthFilter extends OncePerRequestFilter {
    
    @Autowired
    private JwtService jwtService;
    
    @Autowired
    private UserDetailServiceImpl userDetailsService;
    
    @Override
    protected void doFilterInternal(
        HttpServletRequest request, 
        HttpServletResponse response, 
        FilterChain filterChain
    ) throws ServletException, IOException {
        
        String authHeader = request.getHeader("Authorization");
        
        if (authHeader != null && authHeader.startsWith("Bearer ")) {
            String token = authHeader.substring(7);
            String username = jwtService.extractUsername(token);
            
            if (username != null && SecurityContextHolder.getContext().getAuthentication() == null) {
                UserDetails userDetails = userDetailsService.loadUserByUsername(username);
                
                if (jwtService.validateToken(token, userDetails)) {
                    UsernamePasswordAuthenticationToken authToken = 
                        new UsernamePasswordAuthenticationToken(
                            userDetails, 
                            null, 
                            userDetails.getAuthorities()
                        );
                    
                    SecurityContextHolder.getContext().setAuthentication(authToken);
                }
            }
        }
        
        filterChain.doFilter(request, response);
    }
}

// Automatically applied to all requests by Spring Security
```

---

### **Accessing Authenticated User**

**MERN:**
```javascript
router.get('/api/profile', authMiddleware, (req, res) => {
    const user = req.user;  // Simple!
    
    res.json({
        username: user.username,
        roles: user.roles
    });
});
```

**Spring Boot:**
```java
@RestController
public class UserController {
    
    @GetMapping("/api/profile")
    public ResponseEntity<UserProfile> getProfile(
        @AuthenticationPrincipal CustomUserDetails user  // Type-safe!
    ) {
        return ResponseEntity.ok(new UserProfile(
            user.getUsername(),
            user.getAuthorities()
        ));
    }
}
```

---

### **Role-Based Authorization**

**MERN:**
```javascript
const requireRole = (role) => {
    return (req, res, next) => {
        if (!req.user.roles.includes(role)) {
            return res.status(403).json({ message: 'Forbidden' });
        }
        next();
    };
};

router.get('/admin/users', 
    authMiddleware, 
    requireRole('ADMIN'), 
    getAllUsers
);
```

**Spring Boot:**
```java
@RestController
public class AdminController {
    
    @PreAuthorize("hasRole('ADMIN')")  // Declarative!
    @GetMapping("/admin/users")
    public ResponseEntity<List<User>> getAllUsers() {
        // Only executes if user has ADMIN role
        return ResponseEntity.ok(users);
    }
}
```

---

## 🔴 **BOILERPLATE vs YOUR CODE - FINAL SUMMARY**

### **🔴 SPRING FRAMEWORK BOILERPLATE (60%):**

**Required by Framework:**
1. Extend `OncePerRequestFilter`
2. Override `doFilterInternal()`
3. Use `SecurityContextHolder` for auth storage
4. Create `UsernamePasswordAuthenticationToken`
5. Call `filterChain.doFilter()`
6. Implement `UserDetailsService` interface
7. Return `UserDetails` type
8. Use `@PreAuthorize` for authorization
9. Configure `SecurityFilterChain` in SecurityConfig
10. All the annotations: `@Component`, `@Autowired`, `@Bean`, etc.

**Why?**
- Spring Security's architecture requires these contracts
- Ensures consistency across all Spring applications
- Enables powerful features (AOP, DI, transaction management)

---

### **🟢 YOUR BUSINESS LOGIC (40%):**

**What You Actually Define:**
1. JWT extraction logic
2. Token validation rules
3. Database query for user loading
4. Password encoding algorithm (BCrypt)
5. Role structure (ADMIN, USER, etc.)
6. Authorization rules (which URLs are protected)
7. Token expiration times
8. Error messages
9. Database schema (UserInfo, RefreshToken, etc.)
10. Business logic in controllers

---

## 🎓 **WHY SPRING BOOT FEELS "ABSTRACT"**

### **The Learning Curve:**

**MERN:**
```
You see: Every line of code
You control: Everything
Learning curve: Gradual (you add features incrementally)
```

**Spring Boot:**
```
You see: Annotations and interfaces
Framework does: 60% of the work behind the scenes
Learning curve: Steep initially (need to understand the contracts)
```

### **The Trade-off:**

**MERN Advantages:**
- ✅ Full visibility into code flow
- ✅ Flexible (do it your way)
- ✅ Less boilerplate
- ✅ Easier for beginners

**Spring Boot Advantages:**
- ✅ Enterprise-grade security out of box
- ✅ Consistent architecture
- ✅ Less code once you understand patterns
- ✅ Powerful features (AOP, transactions, etc.)
- ✅ Better for large teams (enforced structure)

---

## 📚 **KEY TAKEAWAYS**

### **1. Security Context is Thread-Local:**
```java
// Each request has its own SecurityContext
SecurityContextHolder.getContext().setAuthentication(...)
```

### **2. Filter Chain Runs Before Controller:**
```
Request → Filters → Authorization Check → Controller
```

### **3. JWT Validation Has 3 Steps:**
```
1. Extract username from JWT
2. Load user from database
3. Validate token (signature + expiration + username match)
```

### **4. Authentication vs Authorization:**
```
Authentication: "Who are you?" (Login, JWT validation)
Authorization: "What can you do?" (@PreAuthorize, roles)
```

### **5. Spring Security Contracts:**
```
UserDetailsService → Load users
UserDetails → User format
GrantedAuthority → Roles/permissions
AuthenticationManager → Coordinate authentication
```

---

## 🎯 **FINAL COMPLETE FLOW DIAGRAM**

```
┌──────────────────────────────────────────────────────────────────┐
│                        APPLICATION STARTUP                       │
├──────────────────────────────────────────────────────────────────┤
│  1. @SpringBootApplication runs                                  │
│  2. Component scanning finds all beans                           │
│  3. SecurityConfig configures filter chain                       │
│  4. JwtAuthFilter registered in filter chain                     │
│  5. Database connection established                              │
│  6. Tomcat server starts on port 9898                            │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                        PUBLIC ENDPOINT                           │
│                   POST /auth/v1/signup                           │
├──────────────────────────────────────────────────────────────────┤
│  1. Request arrives                                              │
│  2. JwtAuthFilter runs (no token, passes through)                │
│  3. SecurityConfig: /auth/v1/signup is permitAll() ✅            │
│  4. AuthController.SignUp() executes                             │
│  5. Save user to database                                        │
│  6. Generate JWT + refresh token                                 │
│  7. Return tokens to client                                      │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                        LOGIN ENDPOINT                            │
│                   POST /auth/v1/login                            │
├──────────────────────────────────────────────────────────────────┤
│  1. Request arrives with username + password                     │
│  2. JwtAuthFilter runs (no token yet, passes through)            │
│  3. SecurityConfig: /auth/v1/login is permitAll() ✅             │
│  4. TokenController.AuthenticateAndGetToken() executes           │
│  5. authenticationManager.authenticate():                        │
│     ├─ UserDetailsService.loadUserByUsername()                   │
│     ├─ Load user from database                                   │
│     ├─ PasswordEncoder.matches() verifies password               │
│     └─ Returns Authentication object ✅                          │
│  6. Generate JWT + refresh token                                 │
│  7. Return tokens to client                                      │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                    PROTECTED ENDPOINT                            │
│                   GET /api/profile                               │
│              Authorization: Bearer JWT_TOKEN                     │
├──────────────────────────────────────────────────────────────────┤
│  1. Request arrives with JWT                                     │
│  2. JwtAuthFilter.doFilterInternal():                            │
│     ├─ Extract JWT from Authorization header                     │
│     ├─ Extract username from JWT                                 │
│     ├─ Load user from database                                   │
│     ├─ Validate JWT (signature + expiration)                     │
│     └─ Store authentication in SecurityContextHolder ✅          │
│  3. FilterSecurityInterceptor:                                   │
│     ├─ Check if /api/profile requires authentication             │
│     ├─ Check SecurityContextHolder.getAuthentication()           │
│     └─ User is authenticated ✅                                  │
│  4. If @PreAuthorize exists, check roles                         │
│  5. UserController.getProfile() executes                         │
│  6. Access user via @AuthenticationPrincipal                     │
│  7. Return response                                              │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                   REFRESH TOKEN ENDPOINT                         │
│                POST /auth/v1/refreshToken                        │
├──────────────────────────────────────────────────────────────────┤
│  1. Request arrives with refresh token                           │
│  2. JwtAuthFilter runs (passes through)                          │
│  3. TokenController.refreshToken() executes                      │
│  4. Find token in database                                       │
│  5. Verify token not expired                                     │
│  6. Get associated user                                          │
│  7. Generate new JWT                                             │
│  8. Return new JWT + same refresh token                          │
└──────────────────────────────────────────────────────────────────┘
```

---

## 🎉 **CONGRATULATIONS!**

You now understand:
✅ Complete Spring Boot startup flow  
✅ Signup, login, and refresh token flows  
✅ JWT validation and authentication  
✅ Spring Security filter chain  
✅ SecurityContextHolder and thread-local storage  
✅ Role-based authorization  
✅ What's boilerplate vs what's your code  
✅ MERN vs Spring Boot at every level  

**You've mastered the entire authentication flow!** 🚀

The "abstract feeling" comes from Spring Boot doing 60% of the work behind the scenes, but now you know EXACTLY what's happening at every step!
