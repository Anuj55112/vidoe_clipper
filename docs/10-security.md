# 10 - Security Policy: Secrets Encryption & API Boundaries

ScrollStop AI implements a zero-trust local execution security model. Since the platform manages API credentials and personal OAuth session files, protecting user privacy is critical.

---

## 1. Secrets Handling

### Local SQLite DB Encryption
* While default SQLite is a raw binary file, enterprise profiles use **SQLipher** (via `pysqlite3-binary` or `sqlcipher` extensions) to encrypt the SQLite file at rest.
* The encryption key is derived locally using the system's secure keychain storage (macOS Keychain Services or Windows Credential Manager).

### OAuth Token Storage
* YouTube and Instagram refresh tokens are encrypted using **Fernet symmetric encryption** (AES-128 in CBC mode with HMAC-SHA256) before writing to the `channels` table:
  ```python
  from cryptography.fernet import Fernet
  
  def encrypt_token(token: str, key: bytes) -> str:
      f = Fernet(key)
      return f.encrypt(token.encode()).decode()
  ```

---

## 2. API Gateway & CORS Policies

* **CORS Settings**: The FastAPI backend only permits requests originating from `http://localhost:3000` (the Next.js dashboard UI). All foreign origins are rejected.
* **Local Loopback Constraints**: The Uvicorn server is bound strictly to `127.0.0.1`. It does not listen on `0.0.0.0`, protecting the local APIs from network sweeps on public Wi-Fi networks.

---

## 3. Data Privacy (Zero Cloud Upload)

* No media files, video frames, transcripts, or credentials are uploaded to ScrollStop external cloud environments.
* Local processing engines (CPU-based Whisper, Python PySceneDetect) execute completely offline on the host machine.
* External API requests (Gemini, OpenAI) are strictly limited to passing text transcripts and campaign rules. No personal identifiable information (PII) or user media files are transmitted.
