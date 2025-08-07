"""
Test suite for SOLID principle compliance.

This module contains focused tests that validate the SOLID compliance
of our refactored components.
"""

import asyncio
import pytest
import tempfile
from pathlib import Path
from typing import Dict, Any
from unittest.mock import Mock, AsyncMock, patch

# Import our SOLID-compliant modules
from aican.protocols.agent_protocols import AgentInterface, EmailProcessorInterface
from aican.protocols.service_protocols import HTTPHandlerInterface, HealthCheckInterface
from aican.di import DIContainer, DependencyResolutionError
from aican.email.solid_services import (
    EmailAnalyzer, EmailCategorizer, EmailResponseGenerator,
    EmailSecurityScanner, SOLIDEmailProcessor, EmailCategory, Priority
)
from aican.karaoke.solid_handlers import (
    KaraokePageHandler, HealthCheckHandler, SongCatalogHandler,
    VideoGenerationHandler, SongRepository, KaraokeHealthChecker
)
from aican.config.solid_config import (
    SOLIDConfigurationManager, JSONConfigurationProvider, 
    initialize_solid_system
)


class TestDependencyInjection:
    """Test dependency injection container follows SOLID principles."""
    
    def test_container_creation(self):
        """Test DI container can be created."""
        container = DIContainer()
        assert container is not None
    
    def test_singleton_registration_and_resolution(self):
        """Test singleton registration follows SRP and DIP."""
        container = DIContainer()
        
        # Mock interface and implementation
        class TestInterface:
            pass
        
        class TestImplementation(TestInterface):
            def __init__(self):
                self.created_count = 0
        
        # Register as singleton
        container.register_singleton(TestInterface, TestImplementation)
        
        # Resolve multiple times
        instance1 = container.resolve(TestInterface)
        instance2 = container.resolve(TestInterface)
        
        # Should be same instance (singleton)
        assert instance1 is instance2
        assert isinstance(instance1, TestImplementation)
    
    def test_transient_registration_and_resolution(self):
        """Test transient registration creates new instances."""
        container = DIContainer()
        
        class TestInterface:
            pass
        
        class TestImplementation(TestInterface):
            pass
        
        container.register_transient(TestInterface, TestImplementation)
        
        instance1 = container.resolve(TestInterface)
        instance2 = container.resolve(TestInterface)
        
        # Should be different instances (transient)
        assert instance1 is not instance2
        assert isinstance(instance1, TestImplementation)
        assert isinstance(instance2, TestImplementation)
    
    def test_dependency_resolution_error(self):
        """Test proper error handling for unregistered dependencies."""
        container = DIContainer()
        
        class UnregisteredInterface:
            pass
        
        with pytest.raises(DependencyResolutionError):
            container.resolve(UnregisteredInterface)


class TestEmailSOLIDCompliance:
    """Test email services follow SOLID principles."""
    
    @pytest.fixture
    def sample_email(self):
        """Sample email data for testing."""
        return {
            'id': 'test_email_001',
            'subject': 'Important Security Alert',
            'content': 'Please verify your account immediately.',
            'sender': 'security@example.com',
            'attachments': []
        }
    
    def test_email_analyzer_srp(self, sample_email):
        """Test EmailAnalyzer follows Single Responsibility Principle."""
        analyzer = EmailAnalyzer()
        
        # Should only analyze emails - single responsibility
        result = asyncio.run(analyzer.analyze_email(sample_email))
        
        assert result.email_id == 'test_email_001'
        assert isinstance(result.category, EmailCategory)
        assert isinstance(result.priority, Priority)
        assert isinstance(result.key_topics, list)
        assert isinstance(result.confidence_score, float)
    
    def test_email_categorizer_srp(self, sample_email):
        """Test EmailCategorizer follows SRP - only categorizes."""
        analyzer = EmailAnalyzer()
        categorizer = EmailCategorizer(analyzer)
        
        category = asyncio.run(categorizer.categorize_email(sample_email))
        
        assert isinstance(category, str)
        assert category in [cat.value for cat in EmailCategory]
    
    def test_email_response_generator_srp(self, sample_email):
        """Test EmailResponseGenerator follows SRP - only generates responses."""
        generator = EmailResponseGenerator()
        
        response = asyncio.run(generator.generate_response(sample_email))
        
        assert isinstance(response, str)
        assert len(response) > 0
    
    def test_email_security_scanner_srp(self, sample_email):
        """Test EmailSecurityScanner follows SRP - only scans for threats."""
        scanner = EmailSecurityScanner()
        
        result = asyncio.run(scanner.scan_email(sample_email))
        
        assert 'email_id' in result
        assert 'threats' in result
        assert 'risk_score' in result
        assert 'recommendation' in result
        assert isinstance(result['risk_score'], float)
    
    def test_solid_email_processor_composition(self, sample_email):
        """Test SOLIDEmailProcessor properly composes services (ISP/DIP)."""
        # Mock dependencies to test composition
        mock_analyzer = Mock(spec=EmailAnalyzer)
        mock_categorizer = Mock(spec=EmailCategorizer)
        mock_generator = Mock(spec=EmailResponseGenerator)
        mock_scanner = Mock(spec=EmailSecurityScanner)
        
        processor = SOLIDEmailProcessor(
            analyzer=mock_analyzer,
            categorizer=mock_categorizer,
            response_generator=mock_generator,
            security_scanner=mock_scanner
        )
        
        # Verify dependencies are properly injected (DIP)
        assert processor._analyzer is mock_analyzer
        assert processor._categorizer is mock_categorizer
        assert processor._response_generator is mock_generator
        assert processor._security_scanner is mock_scanner


class TestKaraokeSOLIDCompliance:
    """Test karaoke services follow SOLID principles."""
    
    def test_karaoke_page_handler_srp(self):
        """Test KaraokePageHandler follows SRP - only handles page requests."""
        handler = KaraokePageHandler()
        
        # Should only handle page-related paths
        supported_paths = handler.get_supported_paths()
        assert "/" in supported_paths
        assert "/enhanced" in supported_paths
        
        # Should handle GET for pages
        response = handler.handle_get("/", {})
        assert response["content_type"] == "text/html"
        assert response["status_code"] == 200
        
        # Should reject POST (not its responsibility)
        response = handler.handle_post("/", {})
        assert response["status_code"] == 405
    
    def test_health_check_handler_srp(self):
        """Test HealthCheckHandler follows SRP - only handles health checks."""
        mock_health_checker = Mock(spec=KaraokeHealthChecker)
        mock_health_checker.get_service_name.return_value = "test_service"
        
        handler = HealthCheckHandler(mock_health_checker)
        
        # Should only handle health check path
        supported_paths = handler.get_supported_paths()
        assert "/health" in supported_paths
        
        # Should handle GET for health checks
        response = handler.handle_get("/health", {})
        assert response["status_code"] == 200
        assert "data" in response
    
    def test_song_catalog_handler_srp(self):
        """Test SongCatalogHandler follows SRP - only handles song catalog."""
        mock_repository = Mock(spec=SongRepository)
        mock_repository.get_all_songs.return_value = {
            "test_song": {"artist": "Test Artist", "confidence": 0.95}
        }
        
        handler = SongCatalogHandler(mock_repository)
        
        # Should handle song-related paths
        supported_paths = handler.get_supported_paths()
        assert "/api/songs" in supported_paths
        assert "/search" in supported_paths
        
        # Should handle GET for listing songs
        response = handler.handle_get("/api/songs", {})
        assert response["status_code"] == 200
        
        # Should handle POST for searching
        search_data = {"query": "test"}
        mock_repository.search_songs.return_value = {}
        response = handler.handle_post("/search", search_data)
        assert response["status_code"] == 200
    
    def test_song_repository_srp(self):
        """Test SongRepository follows SRP - only manages song data."""
        songs_data = {
            "song1": {"artist": "Artist 1", "confidence": 0.9},
            "song2": {"artist": "Artist 2", "confidence": 0.8}
        }
        
        repository = SongRepository(songs_data)
        
        # Should only handle song data operations
        all_songs = repository.get_all_songs()
        assert len(all_songs) == 2
        
        search_results = repository.search_songs("song1")
        assert "song1" in search_results
        
        assert repository.has_song("song1") == True
        assert repository.has_song("nonexistent") == False
        
        song_data = repository.get_song("song1")
        assert song_data["artist"] == "Artist 1"


class TestConfigurationSOLIDCompliance:
    """Test configuration system follows SOLID principles."""
    
    def test_json_configuration_provider_srp(self):
        """Test JSONConfigurationProvider follows SRP - only provides config."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            test_config = {"test": {"nested": {"value": "test_value"}}}
            import json
            json.dump(test_config, f)
            config_path = Path(f.name)
        
        try:
            provider = JSONConfigurationProvider(config_path)
            
            # Should only provide configuration access
            assert provider.get_config("test.nested.value") == "test_value"
            assert provider.get_config("nonexistent", "default") == "default"
            assert provider.has_config("test.nested.value") == True
            assert provider.has_config("nonexistent") == False
        finally:
            config_path.unlink()
    
    def test_solid_dependency_configurator_srp(self):
        """Test SOLIDDependencyConfigurator follows SRP - only configures DI."""
        mock_config = Mock()
        mock_config.get_config.return_value = {}
        
        container = DIContainer()
        configurator = SOLIDDependencyConfigurator(mock_config, container)
        
        # Should only handle dependency configuration
        configurator._configure_logging()  # Should not raise
        configurator._configure_agents()   # Should not raise
        configurator._configure_services() # Should not raise
        
        # Verify it only configures, doesn't execute business logic
        assert isinstance(configurator._container, DIContainer)
    
    def test_solid_configuration_manager_composition(self):
        """Test SOLIDConfigurationManager properly composes components."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "test_config.json"
            
            manager = SOLIDConfigurationManager(config_path)
            
            # Should compose configuration provider and dependency configurator
            assert hasattr(manager, '_config_provider')
            assert hasattr(manager, '_configurator')
            assert hasattr(manager, '_container')
            
            # Should properly initialize without errors
            manager.initialize()
            assert manager.is_initialized() == True
            
            container = manager.get_container()
            assert isinstance(container, DIContainer)


class TestOpenClosedPrinciple:
    """Test that our system follows Open/Closed Principle."""
    
    def test_new_email_analyzer_can_be_added(self):
        """Test new email analyzers can be added without modifying existing code."""
        
        class AdvancedEmailAnalyzer(EmailAnalyzer):
            """New analyzer that extends functionality without modifying base."""
            
            async def analyze_email(self, email_data):
                result = await super().analyze_email(email_data)
                # Add new functionality
                result.confidence_score = min(result.confidence_score + 0.1, 1.0)
                return result
        
        # Should work with existing interfaces
        advanced_analyzer = AdvancedEmailAnalyzer()
        sample_email = {
            'id': 'test',
            'subject': 'Test',
            'content': 'Test content',
            'sender': 'test@example.com'
        }
        
        result = asyncio.run(advanced_analyzer.analyze_email(sample_email))
        assert isinstance(result.confidence_score, float)
        assert result.confidence_score >= 0.7  # Base + enhancement
    
    def test_new_http_handler_can_be_added(self):
        """Test new HTTP handlers can be added without modifying existing code."""
        
        class CustomAPIHandler:
            """New handler following the interface."""
            
            def __init__(self):
                self._supported_paths = ["/api/custom"]
            
            def get_supported_paths(self):
                return self._supported_paths
            
            def handle_get(self, path, query_params):
                return {"status_code": 200, "content": "Custom API response"}
            
            def handle_post(self, path, data):
                return {"status_code": 405, "content": "Method not allowed"}
        
        # Should work with existing handler interface
        handler = CustomAPIHandler()
        assert "/api/custom" in handler.get_supported_paths()
        
        response = handler.handle_get("/api/custom", {})
        assert response["status_code"] == 200


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])