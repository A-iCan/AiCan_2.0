# LLM API Integration Security Guidelines

## Secure API Key Management

### ❌ What NOT to do:
- Store API keys in code repositories
- Access shared credential vaults without explicit authorization
- Hardcode credentials in configuration files
- Log API keys in application logs

### ✅ Recommended Approach:

#### 1. Environment Variable Pattern
```bash
# Set in your local environment only
export ANTHROPIC_API_KEY="your-key-here"
export OPENAI_API_KEY="your-key-here"
```

#### 2. Local Config File (Gitignored)
```bash
# Create secure local config
echo "ANTHROPIC_API_KEY=your-key" >> .env.local
echo ".env.local" >> .gitignore
chmod 600 .env.local
```

#### 3. macOS Keychain Integration
```bash
# Store securely in macOS keychain
security add-generic-password -a "aican" -s "anthropic-api" -w "your-key"
# Retrieve in code:
# security find-generic-password -a "aican" -s "anthropic-api" -w
```

## LLM API Integration Architecture

### Enhanced LLM Broker (Production Ready)
The existing `services/llm-broker/index.js` can be enhanced with:

1. **Multiple Provider Support** - Claude, GPT-4, etc.
2. **Rate Limiting** - Respect API limits
3. **Error Handling** - Graceful fallbacks
4. **Cost Tracking** - Token usage monitoring
5. **Response Validation** - Schema compliance

### Security Requirements
- API keys loaded at runtime from secure storage
- Request/response logging (without credentials)
- Error boundaries to prevent key leakage
- Network timeout and retry policies
- Input sanitization for prompts

## Next Steps (User Action Required)

1. **Choose your LLM provider** (Claude, GPT-4, etc.)
2. **Obtain API key through official channels**
3. **Configure secure local storage** using one of the patterns above
4. **Test with the enhanced broker** using your own credentials

## Implementation Support

I can help with:
- ✅ Technical integration code
- ✅ Error handling patterns
- ✅ Security best practices
- ✅ Testing frameworks
- ✅ Performance optimization

I cannot help with:
- ❌ Accessing existing API keys
- ❌ Credential discovery
- ❌ Shared vault access
- ❌ Key generation/management services