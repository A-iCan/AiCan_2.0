#!/usr/bin/env python3
"""
AiCan Workflow Templates

Pre-built workflow templates for common AiCan operations including karaoke
processing, Vietnamese lyrics handling, batch operations, and system maintenance.

Features:
- Production-ready workflow templates
- Parameterized configurations
- Best practice implementations
- Integration with AiCan services
- Comprehensive error handling
- Performance optimization

Chain of Command: All templates follow Tu Agent oversight requirements.
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class WorkflowTemplateLibrary:
    """Library of pre-built workflow templates"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.templates = {}
        self._initialize_templates()
    
    def _initialize_templates(self):
        """Initialize all workflow templates"""
        # Karaoke processing templates
        self.templates["karaoke_basic"] = self._create_karaoke_basic_template()
        self.templates["karaoke_enhanced"] = self._create_karaoke_enhanced_template()
        self.templates["vietnamese_karaoke"] = self._create_vietnamese_karaoke_template()
        self.templates["karaoke_batch"] = self._create_karaoke_batch_template()
        
        # System maintenance templates
        self.templates["system_health_check"] = self._create_system_health_check_template()
        self.templates["data_backup"] = self._create_data_backup_template()
        self.templates["log_rotation"] = self._create_log_rotation_template()
        
        # Development templates
        self.templates["code_deployment"] = self._create_code_deployment_template()
        self.templates["testing_pipeline"] = self._create_testing_pipeline_template()
        
        # Data processing templates
        self.templates["data_migration"] = self._create_data_migration_template()
        self.templates["analytics_report"] = self._create_analytics_report_template()
        
        self.logger.info(f"Initialized {len(self.templates)} workflow templates")
    
    def _create_karaoke_basic_template(self) -> Dict[str, Any]:
        """Basic karaoke processing workflow"""
        return {
            "id": "karaoke_basic",
            "name": "Basic Karaoke Processing",
            "description": "Simple karaoke workflow for YouTube videos with audio separation",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "karaoke",
            "requires_approval": True,
            "timeout": 1200,  # 20 minutes
            "max_concurrent_tasks": 3,
            "parameters": {
                "youtube_url": {
                    "type": "string",
                    "required": True,
                    "description": "YouTube video URL to process"
                },
                "quality": {
                    "type": "string",
                    "default": "high",
                    "options": ["low", "medium", "high"],
                    "description": "Audio quality for processing"
                }
            },
            "tasks": [
                {
                    "id": "validate_url",
                    "name": "Validate YouTube URL",
                    "type": "api_call",
                    "parameters": {
                        "url": "https://www.youtube.com/oembed",
                        "method": "GET",
                        "params": {
                            "url": "${input.youtube_url}",
                            "format": "json"
                        }
                    },
                    "timeout": 30,
                    "max_retries": 2
                },
                {
                    "id": "download_audio",
                    "name": "Download Audio",
                    "type": "karaoke_process",
                    "parameters": {
                        "youtube_url": "${input.youtube_url}",
                        "quality": "${input.quality}",
                        "output_format": "wav"
                    },
                    "dependencies": ["validate_url"],
                    "timeout": 600,
                    "max_retries": 3,
                    "retry_delay": 10
                },
                {
                    "id": "separate_audio",
                    "name": "Separate Vocals and Instrumental",
                    "type": "audio_separation",
                    "parameters": {
                        "input_file": "${download_audio.result.audio_file}",
                        "algorithm": "spleeter",
                        "stems": 2
                    },
                    "dependencies": ["download_audio"],
                    "timeout": 300,
                    "max_retries": 2
                },
                {
                    "id": "generate_karaoke",
                    "name": "Generate Karaoke Files",
                    "type": "file_operation",
                    "parameters": {
                        "operation": "copy",
                        "source": "${separate_audio.result.instrumental_file}",
                        "destination": "${download_audio.result.title}_karaoke.wav"
                    },
                    "dependencies": ["separate_audio"],
                    "timeout": 60
                },
                {
                    "id": "cleanup_temp",
                    "name": "Cleanup Temporary Files",
                    "type": "file_operation",
                    "parameters": {
                        "operation": "delete",
                        "source": "${download_audio.result.temp_dir}"
                    },
                    "dependencies": ["generate_karaoke"],
                    "timeout": 30,
                    "condition": "${input.cleanup_temp:true}"
                }
            ],
            "triggers": [
                {
                    "type": "manual",
                    "enabled": True
                },
                {
                    "type": "api_webhook",
                    "enabled": False,
                    "parameters": {
                        "endpoint": "/webhook/karaoke-basic"
                    }
                }
            ],
            "notifications": {
                "on_completion": {
                    "webhook": "${config.notification.webhook_url}",
                    "email": "${config.notification.email}"
                },
                "on_failure": {
                    "webhook": "${config.notification.error_webhook_url}",
                    "email": "${config.notification.admin_email}"
                }
            },
            "tags": ["karaoke", "basic", "youtube", "audio"],
            "resource_limits": {
                "memory_gb": 2,
                "cpu_cores": 2,
                "disk_gb": 5
            }
        }
    
    def _create_karaoke_enhanced_template(self) -> Dict[str, Any]:
        """Enhanced karaoke processing with video generation"""
        return {
            "id": "karaoke_enhanced",
            "name": "Enhanced Karaoke Processing",
            "description": "Advanced karaoke workflow with video generation and lyrics synchronization",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "karaoke",
            "requires_approval": True,
            "timeout": 2400,  # 40 minutes
            "max_concurrent_tasks": 4,
            "parameters": {
                "youtube_url": {
                    "type": "string",
                    "required": True,
                    "description": "YouTube video URL to process"
                },
                "quality": {
                    "type": "string",
                    "default": "high",
                    "options": ["low", "medium", "high", "ultra"],
                    "description": "Processing quality"
                },
                "include_video": {
                    "type": "boolean",
                    "default": True,
                    "description": "Generate karaoke video"
                },
                "sync_lyrics": {
                    "type": "boolean",
                    "default": True,
                    "description": "Synchronize lyrics with audio"
                }
            },
            "tasks": [
                {
                    "id": "validate_url",
                    "name": "Validate YouTube URL",
                    "type": "api_call",
                    "parameters": {
                        "url": "https://www.youtube.com/oembed",
                        "method": "GET",
                        "params": {
                            "url": "${input.youtube_url}",
                            "format": "json"
                        }
                    },
                    "timeout": 30,
                    "max_retries": 2
                },
                {
                    "id": "download_content",
                    "name": "Download Audio and Video",
                    "type": "karaoke_process",
                    "parameters": {
                        "youtube_url": "${input.youtube_url}",
                        "quality": "${input.quality}",
                        "download_video": "${input.include_video}",
                        "output_format": "wav"
                    },
                    "dependencies": ["validate_url"],
                    "timeout": 900,
                    "max_retries": 3,
                    "retry_delay": 15
                },
                {
                    "id": "get_lyrics",
                    "name": "Fetch Song Lyrics",
                    "type": "api_call",
                    "parameters": {
                        "url": "${config.lyrics_api.url}",
                        "method": "POST",
                        "data": {
                            "title": "${download_content.result.title}",
                            "artist": "${download_content.result.artist}"
                        }
                    },
                    "dependencies": ["download_content"],
                    "timeout": 60,
                    "max_retries": 2,
                    "condition": "${input.sync_lyrics}"
                },
                {
                    "id": "separate_audio",
                    "name": "AI-Powered Audio Separation",
                    "type": "audio_separation",
                    "parameters": {
                        "input_file": "${download_content.result.audio_file}",
                        "algorithm": "demucs",
                        "stems": 4,
                        "quality": "${input.quality}"
                    },
                    "dependencies": ["download_content"],
                    "timeout": 600,
                    "max_retries": 2,
                    "retry_delay": 30
                },
                {
                    "id": "sync_lyrics",
                    "name": "Synchronize Lyrics with Audio",
                    "type": "agent_task",
                    "parameters": {
                        "agent_type": "lyrics_synchronizer",
                        "task": {
                            "audio_file": "${separate_audio.result.vocals_file}",
                            "lyrics": "${get_lyrics.result.lyrics}",
                            "algorithm": "forced_alignment"
                        }
                    },
                    "dependencies": ["separate_audio", "get_lyrics"],
                    "timeout": 300,
                    "max_retries": 2,
                    "condition": "${input.sync_lyrics}"
                },
                {
                    "id": "generate_video",
                    "name": "Generate Karaoke Video",
                    "type": "video_generation",
                    "parameters": {
                        "audio_file": "${separate_audio.result.instrumental_file}",
                        "lyrics_file": "${sync_lyrics.result.synchronized_lyrics}",
                        "background_video": "${download_content.result.video_file}",
                        "template": "modern_karaoke",
                        "resolution": "1920x1080"
                    },
                    "dependencies": ["separate_audio", "sync_lyrics"],
                    "timeout": 900,
                    "max_retries": 2,
                    "condition": "${input.include_video}"
                },
                {
                    "id": "quality_check",
                    "name": "Quality Assurance Check",
                    "type": "agent_task",
                    "parameters": {
                        "agent_type": "quality_checker",
                        "task": {
                            "audio_file": "${separate_audio.result.instrumental_file}",
                            "video_file": "${generate_video.result.video_file}",
                            "checks": ["audio_quality", "video_sync", "lyrics_accuracy"]
                        }
                    },
                    "dependencies": ["generate_video"],
                    "timeout": 180,
                    "max_retries": 1
                },
                {
                    "id": "package_output",
                    "name": "Package Final Output",
                    "type": "file_operation",
                    "parameters": {
                        "operation": "archive",
                        "files": [
                            "${separate_audio.result.instrumental_file}",
                            "${generate_video.result.video_file}",
                            "${sync_lyrics.result.synchronized_lyrics}"
                        ],
                        "output": "${download_content.result.title}_karaoke_package.zip"
                    },
                    "dependencies": ["quality_check"],
                    "timeout": 120
                }
            ],
            "triggers": [
                {
                    "type": "manual",
                    "enabled": True
                },
                {
                    "type": "api_webhook",
                    "enabled": True,
                    "parameters": {
                        "endpoint": "/webhook/karaoke-enhanced"
                    }
                }
            ],
            "notifications": {
                "on_completion": {
                    "webhook": "${config.notification.webhook_url}",
                    "email": "${config.notification.email}",
                    "message": "Enhanced karaoke processing completed for: ${download_content.result.title}"
                },
                "on_failure": {
                    "webhook": "${config.notification.error_webhook_url}",
                    "email": "${config.notification.admin_email}",
                    "alert": True
                }
            },
            "tags": ["karaoke", "enhanced", "video", "lyrics", "ai"],
            "resource_limits": {
                "memory_gb": 8,
                "cpu_cores": 4,
                "disk_gb": 20,
                "gpu": 1
            }
        }
    
    def _create_vietnamese_karaoke_template(self) -> Dict[str, Any]:
        """Vietnamese karaoke processing with specialized lyrics handling"""
        return {
            "id": "vietnamese_karaoke",
            "name": "Vietnamese Karaoke Processing",
            "description": "Specialized workflow for Vietnamese karaoke with language-specific processing",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "karaoke",
            "requires_approval": True,
            "timeout": 1800,
            "max_concurrent_tasks": 3,
            "parameters": {
                "youtube_url": {
                    "type": "string",
                    "required": True,
                    "description": "YouTube video URL to process"
                },
                "song_title": {
                    "type": "string",
                    "required": False,
                    "description": "Vietnamese song title"
                },
                "artist": {
                    "type": "string",
                    "required": False,
                    "description": "Vietnamese artist name"
                },
                "dialect": {
                    "type": "string",
                    "default": "northern",
                    "options": ["northern", "central", "southern"],
                    "description": "Vietnamese dialect"
                }
            },
            "tasks": [
                {
                    "id": "validate_url",
                    "name": "Validate YouTube URL",
                    "type": "api_call",
                    "parameters": {
                        "url": "https://www.youtube.com/oembed",
                        "method": "GET",
                        "params": {
                            "url": "${input.youtube_url}",
                            "format": "json"
                        }
                    },
                    "timeout": 30,
                    "max_retries": 2
                },
                {
                    "id": "download_audio",
                    "name": "Download Vietnamese Audio",
                    "type": "karaoke_process",
                    "parameters": {
                        "youtube_url": "${input.youtube_url}",
                        "quality": "high",
                        "language": "vi",
                        "output_format": "wav"
                    },
                    "dependencies": ["validate_url"],
                    "timeout": 600,
                    "max_retries": 3
                },
                {
                    "id": "get_vietnamese_lyrics",
                    "name": "Fetch Vietnamese Lyrics",
                    "type": "vietnamese_lyrics",
                    "parameters": {
                        "song_title": "${input.song_title || download_audio.result.title}",
                        "artist": "${input.artist || download_audio.result.artist}",
                        "dialect": "${input.dialect}",
                        "auto_detect": True
                    },
                    "dependencies": ["download_audio"],
                    "timeout": 120,
                    "max_retries": 3
                },
                {
                    "id": "correct_lyrics",
                    "name": "Vietnamese Lyrics Correction",
                    "type": "agent_task",
                    "parameters": {
                        "agent_type": "vietnamese_corrector",
                        "task": {
                            "lyrics": "${get_vietnamese_lyrics.result.lyrics}",
                            "dialect": "${input.dialect}",
                            "corrections": ["tone_marks", "spelling", "grammar"]
                        }
                    },
                    "dependencies": ["get_vietnamese_lyrics"],
                    "timeout": 180,
                    "max_retries": 2
                },
                {
                    "id": "separate_audio",
                    "name": "Vietnamese Audio Separation",
                    "type": "audio_separation",
                    "parameters": {
                        "input_file": "${download_audio.result.audio_file}",
                        "algorithm": "spleeter",
                        "stems": 2,
                        "language_hint": "vi"
                    },
                    "dependencies": ["download_audio"],
                    "timeout": 400,
                    "max_retries": 2
                },
                {
                    "id": "sync_vietnamese_lyrics",
                    "name": "Synchronize Vietnamese Lyrics",
                    "type": "agent_task",
                    "parameters": {
                        "agent_type": "vietnamese_synchronizer",
                        "task": {
                            "audio_file": "${separate_audio.result.vocals_file}",
                            "lyrics": "${correct_lyrics.result.corrected_lyrics}",
                            "language": "vi",
                            "dialect": "${input.dialect}"
                        }
                    },
                    "dependencies": ["separate_audio", "correct_lyrics"],
                    "timeout": 300,
                    "max_retries": 2
                },
                {
                    "id": "generate_vietnamese_video",
                    "name": "Generate Vietnamese Karaoke Video",
                    "type": "video_generation",
                    "parameters": {
                        "audio_file": "${separate_audio.result.instrumental_file}",
                        "lyrics_file": "${sync_vietnamese_lyrics.result.synchronized_lyrics}",
                        "template": "vietnamese_karaoke",
                        "font": "vietnamese_unicode",
                        "resolution": "1920x1080"
                    },
                    "dependencies": ["sync_vietnamese_lyrics"],
                    "timeout": 600,
                    "max_retries": 2
                }
            ],
            "triggers": [
                {
                    "type": "manual",
                    "enabled": True
                },
                {
                    "type": "api_webhook",
                    "enabled": True,
                    "parameters": {
                        "endpoint": "/webhook/vietnamese-karaoke"
                    }
                }
            ],
            "tags": ["karaoke", "vietnamese", "lyrics", "language"],
            "resource_limits": {
                "memory_gb": 4,
                "cpu_cores": 3,
                "disk_gb": 10
            }
        }
    
    def _create_karaoke_batch_template(self) -> Dict[str, Any]:
        """Batch processing multiple karaoke videos"""
        return {
            "id": "karaoke_batch",
            "name": "Batch Karaoke Processing",
            "description": "Process multiple YouTube videos in parallel for batch karaoke generation",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "batch",
            "requires_approval": True,
            "timeout": 7200,  # 2 hours
            "max_concurrent_tasks": 8,
            "parameters": {
                "youtube_urls": {
                    "type": "array",
                    "required": True,
                    "description": "List of YouTube URLs to process"
                },
                "quality": {
                    "type": "string",
                    "default": "medium",
                    "options": ["low", "medium", "high"],
                    "description": "Processing quality"
                },
                "max_parallel": {
                    "type": "integer",
                    "default": 4,
                    "min": 1,
                    "max": 10,
                    "description": "Maximum parallel processing"
                }
            },
            "tasks": [
                {
                    "id": "validate_urls",
                    "name": "Validate All URLs",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import asyncio
import aiohttp

async def validate_urls(urls):
    results = []
    async with aiohttp.ClientSession() as session:
        for url in urls:
            try:
                async with session.get(f'https://www.youtube.com/oembed?url={url}&format=json') as resp:
                    if resp.status == 200:
                        results.append({'url': url, 'valid': True})
                    else:
                        results.append({'url': url, 'valid': False, 'error': f'HTTP {resp.status}'})
            except Exception as e:
                results.append({'url': url, 'valid': False, 'error': str(e)})
    return results

urls = ${input.youtube_urls}
results = asyncio.run(validate_urls(urls))
print(f'Validated {len([r for r in results if r["valid"]])} of {len(urls)} URLs')
return results
                        """
                    },
                    "timeout": 300
                },
                {
                    "id": "process_batch",
                    "name": "Process Videos in Parallel",
                    "type": "parallel",
                    "parameters": {
                        "tasks": "${validate_urls.result | filter(valid=true) | map(url)}",
                        "max_parallel": "${input.max_parallel}",
                        "template": {
                            "id": "process_single_${index}",
                            "name": "Process Video ${index}",
                            "type": "karaoke_process",
                            "parameters": {
                                "youtube_url": "${item.url}",
                                "quality": "${input.quality}"
                            },
                            "timeout": 1200,
                            "max_retries": 2
                        }
                    },
                    "dependencies": ["validate_urls"],
                    "timeout": 6000
                },
                {
                    "id": "generate_report",
                    "name": "Generate Batch Report",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import json
from datetime import datetime

results = ${process_batch.result}
total = len(results)
successful = len([r for r in results if r.get('status') == 'success'])
failed = total - successful

report = {
    'timestamp': datetime.now().isoformat(),
    'total_videos': total,
    'successful': successful,
    'failed': failed,
    'success_rate': (successful / total * 100) if total > 0 else 0,
    'results': results
}

print(f'Batch processing complete: {successful}/{total} successful ({report["success_rate"]:.1f}%)')
return report
                        """
                    },
                    "dependencies": ["process_batch"],
                    "timeout": 60
                }
            ],
            "triggers": [
                {
                    "type": "manual",
                    "enabled": True
                },
                {
                    "type": "scheduled",
                    "enabled": False,
                    "parameters": {
                        "cron": "0 2 * * 0"  # Weekly on Sunday at 2 AM
                    }
                }
            ],
            "tags": ["karaoke", "batch", "parallel", "bulk"],
            "resource_limits": {
                "memory_gb": 16,
                "cpu_cores": 8,
                "disk_gb": 100
            }
        }
    
    def _create_system_health_check_template(self) -> Dict[str, Any]:
        """System health monitoring and diagnostics"""
        return {
            "id": "system_health_check",
            "name": "System Health Check",
            "description": "Comprehensive system health monitoring and diagnostic workflow",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "maintenance",
            "requires_approval": False,
            "timeout": 600,
            "max_concurrent_tasks": 5,
            "tasks": [
                {
                    "id": "check_disk_space",
                    "name": "Check Disk Space",
                    "type": "shell_command",
                    "parameters": {
                        "command": "df -h"
                    },
                    "timeout": 30
                },
                {
                    "id": "check_memory",
                    "name": "Check Memory Usage",
                    "type": "shell_command",
                    "parameters": {
                        "command": "free -h"
                    },
                    "timeout": 30
                },
                {
                    "id": "check_cpu",
                    "name": "Check CPU Usage",
                    "type": "shell_command",
                    "parameters": {
                        "command": "top -bn1 | grep 'Cpu(s)'"
                    },
                    "timeout": 30
                },
                {
                    "id": "check_services",
                    "name": "Check Critical Services",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import subprocess
import json

services = ['aican-workflow', 'nginx', 'redis']
results = {}

for service in services:
    try:
        result = subprocess.run(['systemctl', 'is-active', service], 
                              capture_output=True, text=True)
        results[service] = {
            'status': result.stdout.strip(),
            'active': result.returncode == 0
        }
    except Exception as e:
        results[service] = {
            'status': 'error',
            'error': str(e),
            'active': False
        }

print(f'Service check: {len([s for s in results.values() if s["active"]])}/{len(services)} active')
return results
                        """
                    },
                    "timeout": 60
                },
                {
                    "id": "check_database",
                    "name": "Check Database Health",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import sqlite3
import os
from datetime import datetime

db_path = '${config.database_path:aican_workflows.db}'
health = {}

try:
    # Check if database exists
    health['exists'] = os.path.exists(db_path)
    
    if health['exists']:
        # Check database size
        health['size_mb'] = os.path.getsize(db_path) / (1024 * 1024)
        
        # Check database connectivity
        with sqlite3.connect(db_path) as conn:
            cursor = conn.execute('SELECT COUNT(*) FROM workflows')
            health['workflow_count'] = cursor.fetchone()[0]
            
            cursor = conn.execute('SELECT COUNT(*) FROM executions')
            health['execution_count'] = cursor.fetchone()[0]
            
        health['status'] = 'healthy'
    else:
        health['status'] = 'missing'
        
except Exception as e:
    health['status'] = 'error'
    health['error'] = str(e)

print(f'Database health: {health["status"]}')
return health
                        """
                    },
                    "timeout": 60
                },
                {
                    "id": "generate_health_report",
                    "name": "Generate Health Report",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import json
from datetime import datetime

# Collect all health check results
disk = ${check_disk_space.result}
memory = ${check_memory.result}
cpu = ${check_cpu.result}
services = ${check_services.result}
database = ${check_database.result}

# Generate overall health score
score = 100
issues = []

# Check database
if database.get('status') != 'healthy':
    score -= 30
    issues.append('Database issues detected')

# Check services
inactive_services = [s for s, info in services.items() if not info.get('active')]
if inactive_services:
    score -= 20
    issues.append(f'Services inactive: {", ".join(inactive_services)}')

# Generate report
report = {
    'timestamp': datetime.now().isoformat(),
    'overall_health_score': max(0, score),
    'status': 'healthy' if score >= 80 else 'degraded' if score >= 60 else 'critical',
    'issues': issues,
    'details': {
        'disk': disk,
        'memory': memory,
        'cpu': cpu,
        'services': services,
        'database': database
    }
}

print(f'System health: {report["status"]} (score: {score}/100)')
return report
                        """
                    },
                    "dependencies": ["check_disk_space", "check_memory", "check_cpu", "check_services", "check_database"],
                    "timeout": 120
                }
            ],
            "triggers": [
                {
                    "type": "scheduled",
                    "enabled": True,
                    "parameters": {
                        "cron": "*/15 * * * *"  # Every 15 minutes
                    }
                },
                {
                    "type": "manual",
                    "enabled": True
                }
            ],
            "notifications": {
                "on_completion": {
                    "condition": "${generate_health_report.result.status != 'healthy'}",
                    "webhook": "${config.notification.health_webhook_url}",
                    "email": "${config.notification.admin_email}"
                }
            },
            "tags": ["system", "health", "monitoring", "maintenance"],
            "resource_limits": {
                "memory_gb": 1,
                "cpu_cores": 1,
                "disk_gb": 1
            }
        }
    
    def _create_data_backup_template(self) -> Dict[str, Any]:
        """Data backup and archival workflow"""
        return {
            "id": "data_backup",
            "name": "Data Backup and Archival",
            "description": "Comprehensive data backup workflow with compression and remote storage",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "maintenance",
            "requires_approval": True,
            "timeout": 3600,
            "parameters": {
                "backup_type": {
                    "type": "string",
                    "default": "incremental",
                    "options": ["full", "incremental", "differential"],
                    "description": "Type of backup to perform"
                },
                "compression": {
                    "type": "boolean",
                    "default": True,
                    "description": "Enable compression"
                }
            },
            "tasks": [
                {
                    "id": "prepare_backup",
                    "name": "Prepare Backup Environment",
                    "type": "shell_command",
                    "parameters": {
                        "command": "mkdir -p /tmp/aican_backup_$(date +%Y%m%d_%H%M%S)"
                    },
                    "timeout": 30
                },
                {
                    "id": "backup_database",
                    "name": "Backup Database",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import sqlite3
import shutil
import os
from datetime import datetime

db_path = '${config.database_path:aican_workflows.db}'
backup_dir = ${prepare_backup.result.stdout.strip()}
backup_file = f'{backup_dir}/database_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'

if os.path.exists(db_path):
    shutil.copy2(db_path, backup_file)
    size = os.path.getsize(backup_file)
    print(f'Database backed up: {backup_file} ({size} bytes)')
    return {'backup_file': backup_file, 'size': size}
else:
    print('Database not found')
    return {'error': 'Database not found'}
                        """
                    },
                    "dependencies": ["prepare_backup"],
                    "timeout": 300
                },
                {
                    "id": "backup_workflows",
                    "name": "Backup Workflow Files",
                    "type": "file_operation",
                    "parameters": {
                        "operation": "copy",
                        "source": "/data/workflows",
                        "destination": "${prepare_backup.result.stdout.strip()}/workflows"
                    },
                    "dependencies": ["prepare_backup"],
                    "timeout": 600
                },
                {
                    "id": "compress_backup",
                    "name": "Compress Backup Archive",
                    "type": "shell_command",
                    "parameters": {
                        "command": "cd ${prepare_backup.result.stdout.strip()}/.. && tar -czf aican_backup_$(date +%Y%m%d_%H%M%S).tar.gz $(basename ${prepare_backup.result.stdout.strip()})"
                    },
                    "dependencies": ["backup_database", "backup_workflows"],
                    "timeout": 900,
                    "condition": "${input.compression}"
                },
                {
                    "id": "cleanup_temp",
                    "name": "Cleanup Temporary Files",
                    "type": "shell_command",
                    "parameters": {
                        "command": "rm -rf ${prepare_backup.result.stdout.strip()}"
                    },
                    "dependencies": ["compress_backup"],
                    "timeout": 60
                }
            ],
            "triggers": [
                {
                    "type": "scheduled",
                    "enabled": True,
                    "parameters": {
                        "cron": "0 2 * * *"  # Daily at 2 AM
                    }
                }
            ],
            "tags": ["backup", "maintenance", "data"],
            "resource_limits": {
                "memory_gb": 2,
                "cpu_cores": 2,
                "disk_gb": 50
            }
        }
    
    def _create_log_rotation_template(self) -> Dict[str, Any]:
        """Log rotation and cleanup"""
        return {
            "id": "log_rotation",
            "name": "Log Rotation and Cleanup",
            "description": "Rotate and cleanup system logs to manage disk space",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "maintenance",
            "requires_approval": False,
            "timeout": 300,
            "tasks": [
                {
                    "id": "rotate_application_logs",
                    "name": "Rotate Application Logs",
                    "type": "shell_command",
                    "parameters": {
                        "command": "find /var/log/aican -name '*.log' -size +100M -exec gzip {} \\;"
                    },
                    "timeout": 120
                },
                {
                    "id": "cleanup_old_logs",
                    "name": "Cleanup Old Log Files",
                    "type": "shell_command",
                    "parameters": {
                        "command": "find /var/log/aican -name '*.log.gz' -mtime +30 -delete"
                    },
                    "dependencies": ["rotate_application_logs"],
                    "timeout": 60
                },
                {
                    "id": "report_disk_usage",
                    "name": "Report Disk Usage",
                    "type": "shell_command",
                    "parameters": {
                        "command": "du -sh /var/log/aican"
                    },
                    "dependencies": ["cleanup_old_logs"],
                    "timeout": 30
                }
            ],
            "triggers": [
                {
                    "type": "scheduled",
                    "enabled": True,
                    "parameters": {
                        "cron": "0 1 * * *"  # Daily at 1 AM
                    }
                }
            ],
            "tags": ["logs", "cleanup", "maintenance"],
            "resource_limits": {
                "memory_gb": 1,
                "cpu_cores": 1,
                "disk_gb": 1
            }
        }
    
    def _create_code_deployment_template(self) -> Dict[str, Any]:
        """Code deployment with testing"""
        return {
            "id": "code_deployment",
            "name": "Code Deployment Pipeline",
            "description": "Complete code deployment with testing and rollback capabilities",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "development",
            "requires_approval": True,
            "timeout": 1800,
            "parameters": {
                "git_branch": {
                    "type": "string",
                    "default": "main",
                    "description": "Git branch to deploy"
                },
                "environment": {
                    "type": "string",
                    "default": "staging",
                    "options": ["staging", "production"],
                    "description": "Deployment environment"
                },
                "run_tests": {
                    "type": "boolean",
                    "default": True,
                    "description": "Run tests before deployment"
                }
            },
            "tasks": [
                {
                    "id": "checkout_code",
                    "name": "Checkout Code",
                    "type": "shell_command",
                    "parameters": {
                        "command": "git fetch origin && git checkout ${input.git_branch} && git pull origin ${input.git_branch}"
                    },
                    "timeout": 120
                },
                {
                    "id": "install_dependencies",
                    "name": "Install Dependencies",
                    "type": "shell_command",
                    "parameters": {
                        "command": "pip install -r requirements.txt"
                    },
                    "dependencies": ["checkout_code"],
                    "timeout": 300
                },
                {
                    "id": "run_tests",
                    "name": "Run Test Suite",
                    "type": "shell_command",
                    "parameters": {
                        "command": "python -m pytest tests/ -v --tb=short"
                    },
                    "dependencies": ["install_dependencies"],
                    "timeout": 600,
                    "condition": "${input.run_tests}"
                },
                {
                    "id": "backup_current",
                    "name": "Backup Current Version",
                    "type": "shell_command",
                    "parameters": {
                        "command": "cp -r /opt/aican /opt/aican_backup_$(date +%Y%m%d_%H%M%S)"
                    },
                    "dependencies": ["run_tests"],
                    "timeout": 120
                },
                {
                    "id": "deploy_code",
                    "name": "Deploy New Code",
                    "type": "shell_command",
                    "parameters": {
                        "command": "rsync -av --exclude='.git' . /opt/aican/"
                    },
                    "dependencies": ["backup_current"],
                    "timeout": 300
                },
                {
                    "id": "restart_services",
                    "name": "Restart Services",
                    "type": "shell_command",
                    "parameters": {
                        "command": "systemctl restart aican-workflow aican-api aican-dashboard"
                    },
                    "dependencies": ["deploy_code"],
                    "timeout": 60
                },
                {
                    "id": "health_check",
                    "name": "Post-Deployment Health Check",
                    "type": "api_call",
                    "parameters": {
                        "url": "http://localhost:8000/health",
                        "method": "GET",
                        "expected_status": 200
                    },
                    "dependencies": ["restart_services"],
                    "timeout": 60,
                    "max_retries": 5,
                    "retry_delay": 10
                }
            ],
            "triggers": [
                {
                    "type": "api_webhook",
                    "enabled": True,
                    "parameters": {
                        "endpoint": "/webhook/deploy"
                    }
                }
            ],
            "tags": ["deployment", "development", "ci/cd"],
            "resource_limits": {
                "memory_gb": 4,
                "cpu_cores": 2,
                "disk_gb": 10
            }
        }
    
    def _create_testing_pipeline_template(self) -> Dict[str, Any]:
        """Comprehensive testing pipeline"""
        return {
            "id": "testing_pipeline",
            "name": "Comprehensive Testing Pipeline",
            "description": "Full testing pipeline with unit, integration, and performance tests",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "development",
            "requires_approval": False,
            "timeout": 2400,
            "max_concurrent_tasks": 4,
            "parameters": {
                "test_types": {
                    "type": "array",
                    "default": ["unit", "integration", "performance"],
                    "options": ["unit", "integration", "performance", "security"],
                    "description": "Types of tests to run"
                },
                "coverage_threshold": {
                    "type": "integer",
                    "default": 80,
                    "min": 0,
                    "max": 100,
                    "description": "Minimum code coverage percentage"
                }
            },
            "tasks": [
                {
                    "id": "setup_test_env",
                    "name": "Setup Test Environment",
                    "type": "shell_command",
                    "parameters": {
                        "command": "python -m venv test_env && source test_env/bin/activate && pip install -r requirements.txt -r requirements-test.txt"
                    },
                    "timeout": 300
                },
                {
                    "id": "run_unit_tests",
                    "name": "Run Unit Tests",
                    "type": "shell_command",
                    "parameters": {
                        "command": "source test_env/bin/activate && python -m pytest tests/unit/ -v --cov=aican --cov-report=xml --cov-report=html"
                    },
                    "dependencies": ["setup_test_env"],
                    "timeout": 600,
                    "condition": "'unit' in ${input.test_types}"
                },
                {
                    "id": "run_integration_tests",
                    "name": "Run Integration Tests",
                    "type": "shell_command",
                    "parameters": {
                        "command": "source test_env/bin/activate && python -m pytest tests/integration/ -v"
                    },
                    "dependencies": ["setup_test_env"],
                    "timeout": 900,
                    "condition": "'integration' in ${input.test_types}"
                },
                {
                    "id": "run_performance_tests",
                    "name": "Run Performance Tests",
                    "type": "shell_command",
                    "parameters": {
                        "command": "source test_env/bin/activate && python -m pytest tests/performance/ -v --benchmark-only"
                    },
                    "dependencies": ["setup_test_env"],
                    "timeout": 1200,
                    "condition": "'performance' in ${input.test_types}"
                },
                {
                    "id": "check_coverage",
                    "name": "Check Code Coverage",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import xml.etree.ElementTree as ET
import os

coverage_threshold = ${input.coverage_threshold}

if os.path.exists('coverage.xml'):
    tree = ET.parse('coverage.xml')
    root = tree.getroot()
    
    # Get overall coverage
    coverage = float(root.attrib.get('line-rate', 0)) * 100
    
    result = {
        'coverage_percent': coverage,
        'threshold': coverage_threshold,
        'passed': coverage >= coverage_threshold
    }
    
    print(f'Code coverage: {coverage:.1f}% (threshold: {coverage_threshold}%)')
    
    if not result['passed']:
        raise Exception(f'Coverage {coverage:.1f}% below threshold {coverage_threshold}%')
    
    return result
else:
    print('No coverage report found')
    return {'error': 'No coverage report found'}
                        """
                    },
                    "dependencies": ["run_unit_tests"],
                    "timeout": 60
                },
                {
                    "id": "generate_test_report",
                    "name": "Generate Test Report",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import json
from datetime import datetime

# Collect test results
unit_result = ${run_unit_tests.result} if 'unit' in ${input.test_types} else None
integration_result = ${run_integration_tests.result} if 'integration' in ${input.test_types} else None
performance_result = ${run_performance_tests.result} if 'performance' in ${input.test_types} else None
coverage_result = ${check_coverage.result}

report = {
    'timestamp': datetime.now().isoformat(),
    'test_types': ${input.test_types},
    'coverage': coverage_result,
    'results': {
        'unit': unit_result,
        'integration': integration_result,
        'performance': performance_result
    },
    'overall_status': 'passed' if all(r['return_code'] == 0 for r in [unit_result, integration_result, performance_result] if r) else 'failed'
}

print(f'Testing pipeline: {report["overall_status"]}')
return report
                        """
                    },
                    "dependencies": ["check_coverage"],
                    "timeout": 120
                },
                {
                    "id": "cleanup_test_env",
                    "name": "Cleanup Test Environment",
                    "type": "shell_command",
                    "parameters": {
                        "command": "rm -rf test_env"
                    },
                    "dependencies": ["generate_test_report"],
                    "timeout": 60
                }
            ],
            "triggers": [
                {
                    "type": "api_webhook",
                    "enabled": True,
                    "parameters": {
                        "endpoint": "/webhook/test"
                    }
                }
            ],
            "tags": ["testing", "quality", "development"],
            "resource_limits": {
                "memory_gb": 6,
                "cpu_cores": 4,
                "disk_gb": 5
            }
        }
    
    def _create_data_migration_template(self) -> Dict[str, Any]:
        """Data migration workflow"""
        return {
            "id": "data_migration",
            "name": "Data Migration Pipeline",
            "description": "Migrate data between systems with validation and rollback",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "data",
            "requires_approval": True,
            "timeout": 3600,
            "parameters": {
                "source_db": {
                    "type": "string",
                    "required": True,
                    "description": "Source database connection string"
                },
                "target_db": {
                    "type": "string",
                    "required": True,
                    "description": "Target database connection string"
                },
                "batch_size": {
                    "type": "integer",
                    "default": 1000,
                    "description": "Migration batch size"
                }
            },
            "tasks": [
                {
                    "id": "validate_connections",
                    "name": "Validate Database Connections",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import sqlite3

source_db = '${input.source_db}'
target_db = '${input.target_db}'

try:
    # Test source connection
    with sqlite3.connect(source_db) as conn:
        cursor = conn.execute('SELECT COUNT(*) FROM workflows')
        source_count = cursor.fetchone()[0]
    
    # Test target connection
    with sqlite3.connect(target_db) as conn:
        cursor = conn.execute('SELECT name FROM sqlite_master WHERE type="table"')
        target_tables = [row[0] for row in cursor.fetchall()]
    
    return {
        'source_records': source_count,
        'target_tables': target_tables,
        'connections_valid': True
    }
except Exception as e:
    raise Exception(f'Connection validation failed: {e}')
                        """
                    },
                    "timeout": 60
                },
                {
                    "id": "backup_target",
                    "name": "Backup Target Database",
                    "type": "shell_command",
                    "parameters": {
                        "command": "cp ${input.target_db} ${input.target_db}.backup.$(date +%Y%m%d_%H%M%S)"
                    },
                    "dependencies": ["validate_connections"],
                    "timeout": 300
                },
                {
                    "id": "migrate_data",
                    "name": "Migrate Data",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import sqlite3
import json

source_db = '${input.source_db}'
target_db = '${input.target_db}'
batch_size = ${input.batch_size}

migrated_records = 0

try:
    with sqlite3.connect(source_db) as source_conn, sqlite3.connect(target_db) as target_conn:
        # Get all workflows from source
        source_cursor = source_conn.execute('SELECT * FROM workflows')
        columns = [description[0] for description in source_cursor.description]
        
        while True:
            rows = source_cursor.fetchmany(batch_size)
            if not rows:
                break
            
            # Insert into target
            placeholders = ','.join(['?' for _ in columns])
            target_conn.executemany(
                f'INSERT OR REPLACE INTO workflows ({",".join(columns)}) VALUES ({placeholders})',
                rows
            )
            target_conn.commit()
            
            migrated_records += len(rows)
    
    return {
        'migrated_records': migrated_records,
        'status': 'success'
    }
except Exception as e:
    raise Exception(f'Migration failed: {e}')
                        """
                    },
                    "dependencies": ["backup_target"],
                    "timeout": 2400
                },
                {
                    "id": "validate_migration",
                    "name": "Validate Migration",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import sqlite3

source_db = '${input.source_db}'
target_db = '${input.target_db}'

with sqlite3.connect(source_db) as source_conn, sqlite3.connect(target_db) as target_conn:
    # Count records in both databases
    source_count = source_conn.execute('SELECT COUNT(*) FROM workflows').fetchone()[0]
    target_count = target_conn.execute('SELECT COUNT(*) FROM workflows').fetchone()[0]
    
    # Validate data integrity
    sample_records = source_conn.execute('SELECT id, name FROM workflows LIMIT 10').fetchall()
    validation_errors = 0
    
    for record_id, name in sample_records:
        target_record = target_conn.execute('SELECT name FROM workflows WHERE id = ?', (record_id,)).fetchone()
        if not target_record or target_record[0] != name:
            validation_errors += 1
    
    result = {
        'source_count': source_count,
        'target_count': target_count,
        'records_match': source_count == target_count,
        'validation_errors': validation_errors,
        'validation_passed': validation_errors == 0 and source_count == target_count
    }
    
    if not result['validation_passed']:
        raise Exception(f'Migration validation failed: {validation_errors} errors, count mismatch: {source_count} vs {target_count}')
    
    return result
                        """
                    },
                    "dependencies": ["migrate_data"],
                    "timeout": 300
                }
            ],
            "triggers": [
                {
                    "type": "manual",
                    "enabled": True
                }
            ],
            "tags": ["data", "migration", "database"],
            "resource_limits": {
                "memory_gb": 4,
                "cpu_cores": 2,
                "disk_gb": 20
            }
        }
    
    def _create_analytics_report_template(self) -> Dict[str, Any]:
        """Analytics and reporting workflow"""
        return {
            "id": "analytics_report",
            "name": "Analytics Report Generation",
            "description": "Generate comprehensive analytics reports with visualizations",
            "version": "1.0.0",
            "author": "AiCan System",
            "category": "analytics",
            "requires_approval": False,
            "timeout": 1800,
            "parameters": {
                "report_period": {
                    "type": "string",
                    "default": "weekly",
                    "options": ["daily", "weekly", "monthly"],
                    "description": "Report time period"
                },
                "include_charts": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include visualization charts"
                }
            },
            "tasks": [
                {
                    "id": "collect_metrics",
                    "name": "Collect System Metrics",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import sqlite3
import json
from datetime import datetime, timedelta

# Calculate date range based on report period
period = '${input.report_period}'
end_date = datetime.now()

if period == 'daily':
    start_date = end_date - timedelta(days=1)
elif period == 'weekly':
    start_date = end_date - timedelta(days=7)
else:  # monthly
    start_date = end_date - timedelta(days=30)

# Collect metrics from database
db_path = '${config.database_path:aican_workflows.db}'

with sqlite3.connect(db_path) as conn:
    # Workflow metrics
    workflows_created = conn.execute(
        'SELECT COUNT(*) FROM workflows WHERE created_at >= ?',
        (start_date.isoformat(),)
    ).fetchone()[0]
    
    # Execution metrics
    executions_started = conn.execute(
        'SELECT COUNT(*) FROM executions WHERE created_at >= ?',
        (start_date.isoformat(),)
    ).fetchone()[0]
    
    executions_completed = conn.execute(
        'SELECT COUNT(*) FROM executions WHERE created_at >= ? AND status = "completed"',
        (start_date.isoformat(),)
    ).fetchone()[0]
    
    executions_failed = conn.execute(
        'SELECT COUNT(*) FROM executions WHERE created_at >= ? AND status = "failed"',
        (start_date.isoformat(),)
    ).fetchone()[0]

metrics = {
    'period': period,
    'start_date': start_date.isoformat(),
    'end_date': end_date.isoformat(),
    'workflows_created': workflows_created,
    'executions_started': executions_started,
    'executions_completed': executions_completed,
    'executions_failed': executions_failed,
    'success_rate': (executions_completed / max(1, executions_started)) * 100
}

print(f'Collected metrics for {period} period: {executions_started} executions, {metrics["success_rate"]:.1f}% success rate')
return metrics
                        """
                    },
                    "timeout": 120
                },
                {
                    "id": "generate_charts",
                    "name": "Generate Visualization Charts",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import json
import base64
from datetime import datetime

metrics = ${collect_metrics.result}

# Simulate chart generation (in real implementation, use matplotlib/plotly)
charts = {
    'success_rate_chart': {
        'type': 'pie',
        'data': {
            'completed': metrics['executions_completed'],
            'failed': metrics['executions_failed']
        },
        'title': 'Execution Success Rate'
    },
    'workflow_trend_chart': {
        'type': 'line',
        'data': {
            'workflows': metrics['workflows_created'],
            'executions': metrics['executions_started']
        },
        'title': 'Workflow Activity Trend'
    }
}

print(f'Generated {len(charts)} charts')
return charts
                        """
                    },
                    "dependencies": ["collect_metrics"],
                    "timeout": 300,
                    "condition": "${input.include_charts}"
                },
                {
                    "id": "generate_report",
                    "name": "Generate Final Report",
                    "type": "python_script",
                    "parameters": {
                        "script_content": """
import json
from datetime import datetime

metrics = ${collect_metrics.result}
charts = ${generate_charts.result} if ${input.include_charts} else {}

# Generate comprehensive report
report = {
    'title': f'AiCan System Analytics Report - {metrics["period"].title()}',
    'generated_at': datetime.now().isoformat(),
    'period': {
        'type': metrics['period'],
        'start_date': metrics['start_date'],
        'end_date': metrics['end_date']
    },
    'summary': {
        'workflows_created': metrics['workflows_created'],
        'total_executions': metrics['executions_started'],
        'successful_executions': metrics['executions_completed'],
        'failed_executions': metrics['executions_failed'],
        'success_rate_percent': round(metrics['success_rate'], 2)
    },
    'insights': [
        f"System processed {metrics['executions_started']} workflow executions",
        f"Success rate of {metrics['success_rate']:.1f}% maintained",
        f"{metrics['workflows_created']} new workflows created"
    ],
    'charts': charts if ${input.include_charts} else None,
    'recommendations': []
}

# Add recommendations based on metrics
if metrics['success_rate'] < 90:
    report['recommendations'].append('Consider investigating failed executions to improve success rate')

if metrics['workflows_created'] == 0:
    report['recommendations'].append('No new workflows created - consider workflow development activities')

print(f'Generated analytics report: {report["title"]}')
return report
                        """
                    },
                    "dependencies": ["collect_metrics", "generate_charts"],
                    "timeout": 120
                },
                {
                    "id": "export_report",
                    "name": "Export Report",
                    "type": "file_operation",
                    "parameters": {
                        "operation": "create",
                        "destination": "/tmp/analytics_report_${input.report_period}_$(date +%Y%m%d).json",
                        "content": "${generate_report.result}"
                    },
                    "dependencies": ["generate_report"],
                    "timeout": 60
                }
            ],
            "triggers": [
                {
                    "type": "scheduled",
                    "enabled": True,
                    "parameters": {
                        "cron": "0 9 * * 1"  # Weekly on Monday at 9 AM
                    }
                }
            ],
            "notifications": {
                "on_completion": {
                    "email": "${config.notification.analytics_email}",
                    "subject": "Analytics Report - ${input.report_period}",
                    "body": "Analytics report generated successfully. Success rate: ${generate_report.result.summary.success_rate_percent}%"
                }
            },
            "tags": ["analytics", "reporting", "metrics"],
            "resource_limits": {
                "memory_gb": 2,
                "cpu_cores": 2,
                "disk_gb": 2
            }
        }
    
    def get_template(self, template_id: str) -> Optional[Dict[str, Any]]:
        """Get workflow template by ID"""
        return self.templates.get(template_id)
    
    def list_templates(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all templates, optionally filtered by category"""
        templates = list(self.templates.values())
        
        if category:
            templates = [t for t in templates if t.get("category") == category]
        
        return templates
    
    def get_template_categories(self) -> List[str]:
        """Get all unique template categories"""
        categories = set()
        for template in self.templates.values():
            if "category" in template:
                categories.add(template["category"])
        
        return sorted(list(categories))
    
    def create_workflow_from_template(self, template_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create workflow definition from template with parameters"""
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")
        
        # Create a copy of the template
        workflow_def = template.copy()
        
        # Generate unique ID
        workflow_def["id"] = str(uuid4())
        workflow_def["created_at"] = datetime.now()
        workflow_def["updated_at"] = datetime.now()
        
        # Apply parameters
        workflow_def = self._apply_template_parameters(workflow_def, parameters)
        
        return workflow_def
    
    def _apply_template_parameters(self, workflow_def: Dict[str, Any], parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Apply parameters to workflow template"""
        import copy
        from datetime import datetime
        
        # Deep copy to avoid modifying original template
        result = copy.deepcopy(workflow_def)
        
        def replace_parameters(obj):
            """Recursively replace parameters in nested structures"""
            if isinstance(obj, dict):
                return {k: replace_parameters(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [replace_parameters(item) for item in obj]
            elif isinstance(obj, str):
                # Replace parameter placeholders in strings
                for param_name, param_value in parameters.items():
                    placeholder = f"${{input.{param_name}}}"
                    if placeholder in obj:
                        # If the entire string is just the placeholder, replace with the actual value
                        if obj == placeholder:
                            return param_value
                        # Otherwise, replace the placeholder within the string
                        obj = obj.replace(placeholder, str(param_value))
                return obj
            else:
                return obj
        
        # Apply parameter replacement recursively
        result = replace_parameters(result)
        
        return result


# Global template library instance
template_library = WorkflowTemplateLibrary()


def get_template_library() -> WorkflowTemplateLibrary:
    """Get the global template library instance"""
    return template_library


if __name__ == "__main__":
    # Demonstrate template library usage
    library = WorkflowTemplateLibrary()
    
    print(f"Available templates: {len(library.templates)}")
    print(f"Categories: {library.get_template_categories()}")
    
    # Show basic karaoke template
    basic_karaoke = library.get_template("karaoke_basic")
    if basic_karaoke:
        print(f"\nBasic Karaoke Template:")
        print(f"  Name: {basic_karaoke['name']}")
        print(f"  Tasks: {len(basic_karaoke['tasks'])}")
        print(f"  Timeout: {basic_karaoke['timeout']} seconds")
    
    # Create workflow from template
    try:
        workflow = library.create_workflow_from_template("karaoke_basic", {
            "youtube_url": "https://youtube.com/watch?v=demo",
            "quality": "high"
        })
        print(f"\nCreated workflow from template: {workflow['id']}")
    except Exception as e:
        print(f"Failed to create workflow from template: {e}")