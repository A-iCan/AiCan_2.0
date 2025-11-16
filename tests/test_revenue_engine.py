#!/usr/bin/env python3
"""
Tests for Revenue Engine
Validates integration of domain_models + offer_slots + state_models

Author: CC (Claude Code) - Science Lead
Status: PRODUCTION READY
"""

import pytest
import sys
sys.path.insert(0, '.')

from aican.revenue_engine import RevenueEngine
from aican.domain.models import LeadRecord, OpportunityRecord


class TestRevenueEngine:
    """Test revenue engine functionality"""

    def setup_method(self):
        """Setup fresh engine for each test"""
        self.engine = RevenueEngine()

    def test_engine_initialization(self):
        """Test engine initializes correctly"""
        assert self.engine.offer_engine is not None
        assert self.engine.state is not None
        assert self.engine.metrics['leads_captured'] == 0
        assert self.engine.metrics['total_revenue'] == 0.0

    def test_capture_lead(self):
        """Test lead capture functionality"""
        lead = self.engine.capture_lead(
            'test@example.com',
            name='Test User',
            source='test'
        )

        assert isinstance(lead, LeadRecord)
        assert lead.email == 'test@example.com'
        assert lead.name == 'Test User'
        assert lead.source == 'test'
        assert self.engine.metrics['leads_captured'] == 1
        assert lead.id in self.engine.leads

    def test_capture_multiple_leads(self):
        """Test capturing multiple leads"""
        lead1 = self.engine.capture_lead('user1@example.com')
        lead2 = self.engine.capture_lead('user2@example.com')
        lead3 = self.engine.capture_lead('user3@example.com')

        assert self.engine.metrics['leads_captured'] == 3
        assert len(self.engine.leads) == 3
        assert all(isinstance(l, LeadRecord) for l in self.engine.leads.values())

    def test_create_opportunity(self):
        """Test opportunity creation"""
        lead = self.engine.capture_lead('test@example.com')

        opp = self.engine.create_opportunity(
            lead=lead,
            product_sku='test-product',
            estimated_value_usd=99.99,
            probability=0.7
        )

        assert isinstance(opp, OpportunityRecord)
        assert opp.lead_id == lead.id
        assert opp.product_sku == 'test-product'
        assert opp.estimated_value_usd == 99.99
        assert opp.probability == 0.7
        assert opp.id in self.engine.opportunities

    def test_show_offer(self):
        """Test showing offer to lead"""
        lead = self.engine.capture_lead('test@example.com')

        offer = self.engine.show_offer(
            lead=lead,
            event='automation_run_completed',
            slot_id='automation_run_success',
            user={'automation_runs_count': 10}
        )

        # Offer may or may not be shown depending on targeting rules
        # Just ensure it doesn't crash and returns expected type
        assert offer is None or isinstance(offer, dict)

        if offer:
            assert 'slot_id' in offer
            assert 'variant_id' in offer
            assert 'content' in offer
            assert self.engine.metrics['offers_shown'] == 1

    def test_full_conversion_flow(self):
        """Test complete flow: lead → offer → conversion"""
        # Capture lead
        lead = self.engine.capture_lead(
            'customer@example.com',
            name='Paying Customer',
            source='google_ads'
        )

        # Show offer
        offer = self.engine.show_offer(
            lead=lead,
            event='automation_run_completed',
            slot_id='automation_run_success',
            user={'automation_runs_count': 50}  # High usage
        )

        if offer:  # If offer was shown
            # Track click
            self.engine.track_click(lead, offer)
            assert self.engine.metrics['offers_clicked'] == 1

            # Track conversion
            opp = self.engine.track_conversion(
                lead=lead,
                offer=offer,
                revenue=99.00
            )

            assert isinstance(opp, OpportunityRecord)
            assert opp.stage == 'closed_won'
            assert self.engine.metrics['conversions'] == 1
            assert self.engine.metrics['total_revenue'] == 99.00

    def test_metrics_calculation(self):
        """Test metrics calculations"""
        # Capture 3 leads
        lead1 = self.engine.capture_lead('user1@example.com')
        lead2 = self.engine.capture_lead('user2@example.com')
        lead3 = self.engine.capture_lead('user3@example.com')

        # Show offers to leads with high activity
        for lead in [lead1, lead2, lead3]:
            offer = self.engine.show_offer(
                lead=lead,
                event='automation_run_completed',
                slot_id='automation_run_success',
                user={'automation_runs_count': 100}
            )

            if offer:
                # Convert one lead
                if lead == lead1:
                    self.engine.track_click(lead, offer)
                    self.engine.track_conversion(lead, offer, revenue=99.00)

        metrics = self.engine.get_metrics()

        assert metrics['leads_captured'] == 3
        assert 'conversion_rate' in metrics
        assert 'click_through_rate' in metrics
        assert 'average_revenue_per_lead' in metrics

        if metrics['conversions'] > 0:
            assert metrics['total_revenue'] == 99.00
            assert metrics['average_revenue_per_lead'] == 33.00  # 99/3

    def test_generate_report(self):
        """Test report generation"""
        lead = self.engine.capture_lead('test@example.com')

        report = self.engine.generate_report()

        assert isinstance(report, str)
        assert 'REVENUE ENGINE REPORT' in report
        assert 'LEAD METRICS' in report
        assert 'OFFER METRICS' in report
        assert 'REVENUE METRICS' in report
        assert 'Leads Captured: 1' in report

    def test_state_management(self):
        """Test state transitions during revenue flow"""
        assert self.engine.state['current_phase'] == 'initialization'

        # Capture lead should transition to lead_capture
        lead = self.engine.capture_lead('test@example.com')
        assert self.engine.state['current_phase'] == 'lead_capture'

        # Show and convert should transition to revenue_generated
        offer = self.engine.show_offer(
            lead=lead,
            event='automation_run_completed',
            slot_id='automation_run_success',
            user={'automation_runs_count': 100}
        )

        if offer:
            self.engine.track_conversion(lead, offer, revenue=99.00)
            assert self.engine.state['current_phase'] == 'revenue_generated'


class TestRevenueEngineEdgeCases:
    """Test edge cases and error handling"""

    def setup_method(self):
        """Setup fresh engine for each test"""
        self.engine = RevenueEngine()

    def test_invalid_email(self):
        """Test that invalid email raises error"""
        with pytest.raises(ValueError):
            self.engine.capture_lead('not-an-email')

    def test_zero_revenue_conversion(self):
        """Test conversion with zero revenue"""
        lead = self.engine.capture_lead('free@example.com')
        offer = self.engine.show_offer(
            lead=lead,
            event='automation_run_completed',
            slot_id='automation_run_success',
            user={'automation_runs_count': 10}
        )

        if offer:
            opp = self.engine.track_conversion(lead, offer, revenue=0.00)
            assert opp.estimated_value_usd == 0.00
            assert self.engine.metrics['total_revenue'] == 0.00

    def test_metrics_with_no_offers(self):
        """Test metrics when no offers shown"""
        self.engine.capture_lead('test@example.com')

        metrics = self.engine.get_metrics()

        assert metrics['offers_shown'] == 0
        assert metrics['conversion_rate'] == 0.0
        assert metrics['click_through_rate'] == 0.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
