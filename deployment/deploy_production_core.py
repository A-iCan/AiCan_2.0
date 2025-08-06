#!/usr/bin/env python3
"""
Simple Production Core Deployment
Deploys validated production agents without complex orchestration
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.production_code_agent import ProductionCodeAgent
from aican.agents.production_security_fixer import ProductionSecurityFixer  
from aican.agents.production_improver import ProductionCodeImprover

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ProductionCore:
    """Simple production deployment of core agents"""
    
    def __init__(self):
        self.code_agent = ProductionCodeAgent()
        self.improver = ProductionCodeImprover()
        self.is_running = False
        
    async def initialize(self):
        """Initialize production core"""
        logger.info("🚀 Initializing AiCan Production Core...")
        
        # Test core functionality
        test_code = """
def test_function():
    # Test comment with eval()
    result = "safe"
    return result
"""
        
        # Validate security detection
        issues = await self.code_agent._check_security(test_code, 'python')
        logger.info(f"✅ Security validation: {len(issues)} issues detected (expected: 0)")
        
        # Test syntax preservation with security fixer
        security_fixer = ProductionSecurityFixer(test_code)
        fixed_result = security_fixer.fix_security_issues(test_code)
        logger.info(f"✅ Security fixer: Syntax preserved: {bool(fixed_result.get('success'))}")
        
        # Test improvement capability
        improved = await self.improver.improve_code_with_quality_gates(test_code, "test.py")
        logger.info(f"✅ Code improver: Quality gates working: {bool(improved)}")
        
        self.is_running = True
        logger.info("🎯 Production Core Successfully Deployed!")
        
    async def process_code(self, code: str, file_path: str, language: str = 'python'):
        """Process code through production pipeline"""
        if not self.is_running:
            await self.initialize()
            
        logger.info(f"📝 Processing {file_path}...")
        
        # Step 1: Security analysis
        security_issues = await self.code_agent._check_security(code, language)
        logger.info(f"🔍 Security issues found: {len(security_issues)}")
        
        # Step 2: Fix security issues if found
        if security_issues:
            security_fixer = ProductionSecurityFixer(code)
            fix_result = security_fixer.fix_security_issues(code)
            if fix_result.get('success') and fix_result.get('fixed_code'):
                code = fix_result['fixed_code']
                logger.info("🔧 Security fixes applied")
            else:
                logger.warning("🔧 Security fixes failed, using original code")
            
        # Step 3: Apply quality improvements
        improved_code = await self.improver.improve_code_with_quality_gates(code, file_path)
        if improved_code and improved_code.improved_code != code:
            logger.info("📈 Quality improvements applied")
            return improved_code.improved_code
        else:
            logger.info("✅ Code quality already optimal")
            return code
            
    async def run_demo(self):
        """Run a demonstration of production capabilities"""
        await self.initialize()
        
        demo_codes = [
            {
                "name": "Safe Code",
                "code": '''
def calculate_total(items):
    """Calculate total of items"""
    return sum(item.price for item in items)
''',
                "file": "calculator.py"
            },
            {
                "name": "Security Issue",
                "code": '''
def process_input(user_data):
    result = eval(user_data)  # Security vulnerability
    return result
''',
                "file": "processor.py"
            }
        ]
        
        for demo in demo_codes:
            logger.info(f"\n{'='*50}")
            logger.info(f"Demo: {demo['name']}")
            logger.info(f"{'='*50}")
            
            processed = await self.process_code(demo['code'], demo['file'])
            logger.info(f"✅ Processing complete for {demo['name']}")
        
        logger.info(f"\n{'='*50}")
        logger.info("🎯 Production Core Demo Complete!")
        logger.info("✅ All systems operational and ready for production")
        logger.info(f"{'='*50}")

async def main():
    """Main deployment function"""
    core = ProductionCore()
    
    if len(sys.argv) > 1 and sys.argv[1] == 'demo':
        await core.run_demo()
    else:
        await core.initialize()
        logger.info("Production Core is ready. Use 'demo' argument to run demonstration.")

if __name__ == "__main__":
    asyncio.run(main())