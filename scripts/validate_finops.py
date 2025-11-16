#!/usr/bin/env python3
"""
FinOps Cost Validation Guardrail for Cloud Run and Cloud Functions

Purpose: Enforce cost discipline by validating cloud resource configurations
         before deployment. Prevents over-provisioning and cost overruns.

Target: Maximum $0.01/hour per service (GCP Cloud Run baseline)

GCP Cloud Run Pricing (as of 2025):
- CPU: $0.00002400/vCPU-second = $0.0864/vCPU-hour
- Memory: $0.00000250/GiB-second = $0.009/GiB-hour
- Requests: $0.40 per million requests (not validated here)

Reference: https://cloud.google.com/run/pricing

Exit Codes:
- 0: All services pass cost validation
- 1: One or more services exceed cost threshold
- 2: Configuration parsing error
"""

import argparse
import re
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


# GCP Cloud Run Pricing Constants (2025 rates)
CPU_COST_PER_HOUR = 0.0864  # USD per vCPU-hour
MEMORY_COST_PER_GIB_HOUR = 0.009  # USD per GiB-hour
DEFAULT_COST_THRESHOLD = 0.01  # USD per hour


@dataclass
class ServiceConfig:
    """Cloud service resource configuration"""
    name: str
    cpu: float  # vCPUs
    memory_gib: float  # GiB
    source_file: str
    line_number: Optional[int] = None

    @property
    def estimated_hourly_cost(self) -> float:
        """Calculate estimated hourly cost"""
        cpu_cost = self.cpu * CPU_COST_PER_HOUR
        memory_cost = self.memory_gib * MEMORY_COST_PER_GIB_HOUR
        return cpu_cost + memory_cost

    def cost_breakdown(self) -> str:
        """Detailed cost breakdown for reporting"""
        cpu_cost = self.cpu * CPU_COST_PER_HOUR
        memory_cost = self.memory_gib * MEMORY_COST_PER_GIB_HOUR
        total = cpu_cost + memory_cost
        return (
            f"  CPU:    {self.cpu} vCPU × ${CPU_COST_PER_HOUR:.4f}/hour = ${cpu_cost:.4f}/hour\n"
            f"  Memory: {self.memory_gib:.2f} GiB × ${MEMORY_COST_PER_GIB_HOUR:.4f}/hour = ${memory_cost:.4f}/hour\n"
            f"  TOTAL:  ${total:.4f}/hour"
        )


def parse_memory_to_gib(memory_str: str) -> float:
    """
    Convert memory string to GiB float

    Supports: '2Gi', '512Mi', '2048M', '2G', etc.
    """
    memory_str = memory_str.strip().upper()

    if memory_str.endswith('GI') or memory_str.endswith('G'):
        return float(re.sub(r'[^0-9.]', '', memory_str))
    elif memory_str.endswith('MI') or memory_str.endswith('M'):
        mib = float(re.sub(r'[^0-9.]', '', memory_str))
        return mib / 1024.0
    else:
        raise ValueError(f"Unsupported memory format: {memory_str}")


def parse_cpu_to_vcpu(cpu_str: str) -> float:
    """
    Convert CPU string to vCPU count

    Supports: '2', '1000m', '500m', etc.
    'm' suffix = millicores (1000m = 1 vCPU)
    """
    cpu_str = str(cpu_str).strip()

    if cpu_str.endswith('m'):
        millicores = int(cpu_str[:-1])
        return millicores / 1000.0
    else:
        return float(cpu_str)


def extract_gcloud_run_deploy_configs(file_path: Path) -> List[ServiceConfig]:
    """
    Extract Cloud Run configurations from gcloud run deploy commands
    in cloudbuild.yaml or shell scripts
    """
    configs = []

    with open(file_path, 'r') as f:
        content = f.read()
        lines = content.split('\n')

    # Pattern: gcloud run deploy <service-name> ... --memory=2Gi --cpu=2
    service_pattern = r'gcloud\s+run\s+deploy\s+(\S+)'
    memory_pattern = r'--memory[=\s]+(\S+)'
    cpu_pattern = r'--cpu[=\s]+(\S+)'

    i = 0
    while i < len(lines):
        line = lines[i]

        # Find service deployment
        service_match = re.search(service_pattern, line)
        if service_match:
            service_name = service_match.group(1)

            # Collect multi-line command (handle backslash continuation)
            full_command = line
            j = i + 1
            while j < len(lines) and ('\\' in lines[j-1] or '--' in lines[j]):
                full_command += ' ' + lines[j]
                j += 1
                if '\\' not in lines[j-1]:
                    break

            # Extract memory and CPU
            memory_match = re.search(memory_pattern, full_command)
            cpu_match = re.search(cpu_pattern, full_command)

            if memory_match and cpu_match:
                try:
                    memory_gib = parse_memory_to_gib(memory_match.group(1))
                    cpu_vcpu = parse_cpu_to_vcpu(cpu_match.group(1))

                    configs.append(ServiceConfig(
                        name=service_name,
                        cpu=cpu_vcpu,
                        memory_gib=memory_gib,
                        source_file=str(file_path),
                        line_number=i + 1
                    ))
                except ValueError as e:
                    print(f"⚠️  Warning: Failed to parse {service_name} at {file_path}:{i+1}: {e}")

        i += 1

    return configs


def extract_yaml_resource_configs(file_path: Path) -> List[ServiceConfig]:
    """
    Extract resource configurations from YAML files
    (e.g., .aican/agents/agents.cloud.v3.yml, kubernetes manifests)
    """
    configs = []

    try:
        with open(file_path, 'r') as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        print(f"⚠️  Warning: Failed to parse YAML {file_path}: {e}")
        return configs

    # Extract from .aican/agents/agents.cloud.v3.yml format
    if 'agents' in data and isinstance(data['agents'], list):
        for agent in data['agents']:
            if 'resources' in agent and isinstance(agent['resources'], dict):
                resources = agent['resources']
                if 'cpu' in resources and 'memory' in resources:
                    try:
                        cpu_vcpu = parse_cpu_to_vcpu(resources['cpu'])
                        memory_gib = parse_memory_to_gib(resources['memory'])

                        configs.append(ServiceConfig(
                            name=agent.get('name', 'unknown'),
                            cpu=cpu_vcpu,
                            memory_gib=memory_gib,
                            source_file=str(file_path)
                        ))
                    except (ValueError, KeyError) as e:
                        print(f"⚠️  Warning: Failed to parse agent {agent.get('name')}: {e}")

    # Extract from kubernetes-style deployment specs
    if 'spec' in data:
        try:
            containers = data['spec']['template']['spec']['containers']
            for container in containers:
                if 'resources' in container and 'limits' in container['resources']:
                    limits = container['resources']['limits']
                    if 'cpu' in limits and 'memory' in limits:
                        cpu_vcpu = parse_cpu_to_vcpu(limits['cpu'])
                        memory_gib = parse_memory_to_gib(limits['memory'])

                        configs.append(ServiceConfig(
                            name=container.get('name', 'unknown'),
                            cpu=cpu_vcpu,
                            memory_gib=memory_gib,
                            source_file=str(file_path)
                        ))
        except (KeyError, TypeError):
            pass  # Not a kubernetes deployment spec

    return configs


def validate_costs(
    configs: List[ServiceConfig],
    threshold: float = DEFAULT_COST_THRESHOLD,
    strict: bool = True
) -> Tuple[bool, List[ServiceConfig]]:
    """
    Validate service costs against threshold

    Returns: (all_passed, failed_services)
    """
    failed = []

    for config in configs:
        cost = config.estimated_hourly_cost
        if cost > threshold:
            failed.append(config)

    return len(failed) == 0, failed


def main():
    parser = argparse.ArgumentParser(
        description="FinOps Cost Validation Guardrail for Cloud Run/Functions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Validate main cloudbuild.yaml
  %(prog)s cloudbuild.yaml

  # Validate with custom threshold
  %(prog)s cloudbuild.yaml --threshold 0.02

  # Validate multiple files
  %(prog)s cloudbuild.yaml .aican/agents/agents.cloud.v3.yml

  # Warning-only mode (non-blocking)
  %(prog)s cloudbuild.yaml --warn-only
        """
    )

    parser.add_argument(
        'files',
        nargs='+',
        type=Path,
        help='Configuration files to validate (cloudbuild.yaml, YAML configs, etc.)'
    )

    parser.add_argument(
        '--threshold',
        type=float,
        default=DEFAULT_COST_THRESHOLD,
        help=f'Maximum cost per service per hour (default: ${DEFAULT_COST_THRESHOLD:.2f})'
    )

    parser.add_argument(
        '--warn-only',
        action='store_true',
        help='Warning mode: report violations but exit 0 (non-blocking)'
    )

    args = parser.parse_args()

    all_configs = []

    # Parse all configuration files
    for file_path in args.files:
        if not file_path.exists():
            print(f"❌ ERROR: File not found: {file_path}")
            return 2

        # Determine file type and extract configs
        if file_path.suffix in ['.yaml', '.yml']:
            if 'cloudbuild' in file_path.name:
                configs = extract_gcloud_run_deploy_configs(file_path)
            else:
                configs = extract_yaml_resource_configs(file_path)
        else:
            configs = extract_gcloud_run_deploy_configs(file_path)

        all_configs.extend(configs)

    if not all_configs:
        print("⚠️  Warning: No Cloud Run/Function configurations found")
        return 0

    # Validate costs
    print("=" * 80)
    print("FinOps Cost Validation Report")
    print("=" * 80)
    print(f"Threshold: ${args.threshold:.4f}/hour per service")
    print(f"Total services analyzed: {len(all_configs)}")
    print()

    passed, failed = validate_costs(all_configs, args.threshold)

    if passed:
        print("✅ All services pass cost validation")
        print()
        for config in all_configs:
            print(f"✅ {config.name}: ${config.estimated_hourly_cost:.4f}/hour")
        return 0
    else:
        print(f"❌ {len(failed)} service(s) EXCEED cost threshold:")
        print()

        for config in failed:
            cost = config.estimated_hourly_cost
            overage = ((cost / args.threshold) - 1) * 100

            print(f"❌ {config.name}")
            print(f"   Source: {config.source_file}")
            if config.line_number:
                print(f"   Line: {config.line_number}")
            print(f"   Configuration:")
            print(f"     CPU: {config.cpu} vCPU")
            print(f"     Memory: {config.memory_gib:.2f} GiB")
            print(f"   Cost Breakdown:")
            print(config.cost_breakdown())
            print(f"   ⚠️  OVERAGE: {overage:.1f}% over threshold (${cost:.4f} vs ${args.threshold:.4f})")
            print()

        # Show passing services for context
        passing = [c for c in all_configs if c not in failed]
        if passing:
            print(f"✅ {len(passing)} service(s) pass validation:")
            for config in passing:
                print(f"   ✅ {config.name}: ${config.estimated_hourly_cost:.4f}/hour")
            print()

        # Recommendations
        print("💡 Recommendations:")
        print("   1. Reduce CPU allocation (e.g., 2 → 1 vCPU = 50% cost reduction)")
        print("   2. Reduce memory allocation (e.g., 2Gi → 512Mi = 75% cost reduction)")
        print("   3. Use Cloud Run min-instances=0 to avoid idle costs")
        print("   4. Consider Cloud Functions for event-driven workloads")
        print("   5. Benchmark actual usage to right-size resources")
        print()

        if args.warn_only:
            print("⚠️  Running in --warn-only mode: exiting 0 (non-blocking)")
            return 0
        else:
            print("❌ FinOps validation FAILED - fix configurations above")
            return 1


if __name__ == '__main__':
    sys.exit(main())
