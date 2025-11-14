# 🚀 MergeProof Marketing Launch Automation Guide

**Status**: ✅ Ready for automated deployment  
**Last Updated**: 2025-10-28

---

## Quick Start (Fully Automated)

### Option 1: With API Credentials (Fully Automated)

```bash
# 1. Copy environment template
cp .env.template .env

# 2. Edit .env with your API credentials
nano .env  # or your preferred editor

# 3. Source credentials
source .env

# 4. Launch campaign (automated posting to all channels)
bash scripts/launch_marketing_campaign.sh
```

### Option 2: Manual Mode (No API Credentials Required)

```bash
# Run without credentials - scripts will output copy for manual posting
bash scripts/launch_marketing_campaign.sh
```

---

## Individual Channel Scripts

Each channel has its own script that can be run independently:

### Hacker News
```bash
bash scripts/post_to_hackernews.sh
```
- Generates pre-filled submission URL
- Opens in browser (requires HN account login)

### Reddit
```bash
bash scripts/post_to_reddit.sh reactjs  # Post to r/reactjs
bash scripts/post_to_reddit.sh webdev   # Post to r/webdev
```
- Uses Reddit API for automated posting
- Requires Reddit app credentials

### Twitter/X
```bash
bash scripts/post_to_twitter.sh 1  # Launch announcement
bash scripts/post_to_twitter.sh 2  # Problem/solution tweet
```
- Uses Twitter API v2
- Requires developer account
- Master script waits 2 hours between tweets

### LinkedIn
```bash
bash scripts/post_to_linkedin.sh
```
- Uses LinkedIn API
- Requires developer app credentials

---

## API Credentials Setup

### Hacker News
- **Requirement**: HN account username & password
- **Setup**: Just your normal login credentials
- **Note**: Submission is semi-automated (opens pre-filled form)

### Reddit
1. Go to https://www.reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Select "script" type
4. Note your client ID and secret
5. Use your Reddit username & password

Required vars:
- `REDDIT_CLIENT_ID`
- `REDDIT_CLIENT_SECRET`
- `REDDIT_USERNAME`
- `REDDIT_PASSWORD`

### Twitter/X
1. Go to https://developer.twitter.com/en/portal/dashboard
2. Create a new app (or use existing)
3. Generate API keys and access tokens
4. Note all 4 credentials

Required vars:
- `TWITTER_API_KEY`
- `TWITTER_API_SECRET`
- `TWITTER_ACCESS_TOKEN`
- `TWITTER_ACCESS_SECRET`

**Note**: May require `twurl` gem: `gem install twurl`

### LinkedIn
1. Go to https://www.linkedin.com/developers/
2. Create a new app
3. Request "w_member_social" permission
4. Generate access token
5. Get your Person URN from API

Required vars:
- `LINKEDIN_ACCESS_TOKEN`
- `LINKEDIN_PERSON_URN`

---

## Monitoring & Analytics

After posting, monitor:

### Engagement Metrics
- **Hacker News**: Upvotes, comments, front page position
- **Reddit**: Upvotes, comments, crosspost count
- **Twitter**: Likes, retweets, replies, impressions
- **LinkedIn**: Likes, comments, shares, views

### Conversion Metrics
- **Landing Page**: Visit tracking (Google Analytics recommended)
- **Gumroad**: Product views, cart additions, purchases

### Response Time
- **Target**: Respond to all questions/comments within 2 hours
- **Priority**: Technical questions, pricing inquiries

---

## Troubleshooting

### "HTTP 403" or "Authentication Failed"
- Check API credentials are correct
- Verify tokens haven't expired
- Ensure app has required permissions

### "Rate Limited"
- Wait and retry (most APIs have hourly/daily limits)
- Reddit: 1 post per 10 minutes
- Twitter: Various limits depending on tier

### "Invalid JSON" or "Parse Error"
- Check for special characters in post text
- Verify JSON escaping in scripts

---

## Manual Fallback

If automation fails, all scripts output the exact copy to post manually:

1. Run script without credentials
2. Copy the outputted text
3. Post manually to each platform
4. Update `logs/marketing_launch_*.log` with URLs

---

## Success Criteria

### Primary Goal
🎯 **First paid MergeProof sale**

### Secondary Goals
- [ ] 100+ landing page visits in first 24 hours
- [ ] 10+ combined upvotes/likes across platforms
- [ ] 5+ meaningful comments/questions
- [ ] 1+ product page visit on Gumroad

---

## Post-Launch Actions

After the campaign launches:

### Immediate (0-2 hours)
- Monitor all channels for engagement
- Respond to initial questions
- Check landing page traffic
- Verify tracking is working

### Short-term (2-24 hours)
- Respond to all comments
- Share early metrics with team
- Adjust copy based on feedback
- Cross-post high-performing content

### Medium-term (1-7 days)
- Analyze conversion funnel
- Identify top-performing channels
- Plan follow-up campaigns
- Celebrate first sale! 🎉

---

## Files Created

All automation scripts are in `scripts/`:
- `launch_marketing_campaign.sh` - Master orchestration script
- `post_to_hackernews.sh` - HN automation
- `post_to_reddit.sh` - Reddit automation
- `post_to_twitter.sh` - Twitter automation
- `post_to_linkedin.sh` - LinkedIn automation

Configuration:
- `.env.template` - Credentials template
- `.env` - Your actual credentials (gitignored)

---

## Security Notes

- `.env` is in `.gitignore` (never commit credentials)
- All API tokens should be treated as secrets
- Use environment variables, never hardcode
- Rotate tokens if compromised
- Use OAuth over password auth when possible

---

**Ready to launch?** Run `bash scripts/launch_marketing_campaign.sh` 🚀
