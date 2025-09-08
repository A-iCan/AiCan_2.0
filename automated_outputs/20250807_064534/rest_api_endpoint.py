To create a FastAPI endpoint for user login with JWT (JSON Web Tokens), we first need to set up a FastAPI application, then define a login endpoint that will authenticate users and generate a JWT for them upon successful authentication. This example will include a simple user authentication process without connecting to a database, focusing on demonstrating JWT usage in FastAPI.

Before starting, ensure you have FastAPI and `python-jose` (a JWT library for Python) installed. You can install them using pip:

```bash
pip install fastapi uvicorn python-jose
```

Here's a step-by-step guide to creating a basic user login system using FastAPI with JWT authentication:

1. **Define User Models**: Define Pydantic models for user login information.

2. **Create JWT Token Generation Function**: Implement a function to generate a JWT token.

3. **Define the Login Endpoint**: Create an endpoint that authenticates the user and returns a JWT.

**app.py**

```python
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from datetime import datetime, timedelta
from pydantic import BaseModel

# Define your app
app = FastAPI()

# To simplify, we're using this as a mock database of users.
# In a real application, you would use a database to store user information securely.
fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    }
}

# JWT Secret and Algorithm
SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class Token(BaseModel):
    access_token: str
    token_type: str

class User(BaseModel):
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = None

class UserInDB(User):
    hashed_password: str

def verify_password(plain_password, hashed_password):
    return plain_password == hashed_password

def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserInDB(**user_dict)

def authenticate_user(fake_db, username: str, password: str):
    user = get_user(fake_db, username)
    if not user or not verify_password(password, user.hashed_password):
        return False
    return user

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(fake_users_db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# Example protected route
@app.get("/users/me", response_model=User)
async def read_users_me(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        user = get_user(fake_users_db, username)
        if user is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return user

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
```

This example includes:
- A mock database `fake_users_db` for demonstration purposes.
- A `verify_password` function to check passwords. In a real application, you should use hashed passwords and a secure method to verify them.
- A `create_access_token` function that generates a JWT.
- A `/token` endpoint that authenticates the user and returns a JWT.
- A protected route `/users/me` that requires a valid JWT to access.

Run your FastAPI app with:

```bash
uvicorn app:app --reload
```

Visit `http://127.0.0.1:8000/docs` in your browser to see the automatically generated API documentation and test the login.

Remember, in a production environment, you should use HTTPS to protect the tokens and user information in transit.
