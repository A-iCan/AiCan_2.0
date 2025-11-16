# Team Bus Polling Agent - Production Deployment
# Based on: docs/bus/TEAM_BUS_KIO_ANALYSIS.md

FROM python:3.10-slim

WORKDIR /app

# Install gh CLI (for GitHub API)
RUN apt-get update && \
    apt-get install -y curl && \
    curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg && \
    chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | tee /etc/apt/sources.list.d/github-cli.list > /dev/null && \
    apt-get update && \
    apt-get install -y gh && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy codebase
COPY . .

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV GITHUB_REPO=A-iCan/AiCan_2.0
ENV TEAM_BUS_ISSUE_NUMBER=525
ENV TEAM_BUS_POLL_INTERVAL=300

# Run Team Bus Polling Agent
CMD ["python", "-m", "aican.agents.team_bus_agent", "--once"]
