#!/usr/bin/env python3
"""
AiCan 2.0 Blackjack Live Player
Interactive real-time Blackjack game with MVP strategy testing
"""

import streamlit as st
import sqlite3
import json
from datetime import datetime
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from blackjack.core.game_engine import BlackjackGame
from phase1a_mvp_deployment import Phase1aMVPDeployment

# Page configuration
st.set_page_config(
    page_title="Blackjack Live Player",
    page_icon="🎲",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Session state initialization
if 'game' not in st.session_state:
    st.session_state.game = BlackjackGame(num_decks=1, feature_flag_db_path='automation/deployment/phase1a_state.db')
    st.session_state.deployment = Phase1aMVPDeployment()
    st.session_state.hands_played = 0
    st.session_state.wins = 0
    st.session_state.losses = 0
    st.session_state.pushes = 0
    st.session_state.total_payout = 0.0

# Title and intro
st.title("🎲 Blackjack Live Player")
st.markdown("**Real-time Blackjack with AiCan MVP Strategy Testing**")

# Sidebar configuration
with st.sidebar:
    st.header("⚙️ Game Configuration")

    # Strategy selection
    strategy_mode = st.radio(
        "Strategy Mode",
        ["BasicStrategy (Baseline)", "hyp_hit_14 (MVP)"],
        help="Choose between baseline and optimized strategy"
    )

    # Get current deployment state
    deployment_state = st.session_state.deployment.get_current_state()
    current_enabled = deployment_state['feature_flag']['enabled']

    if strategy_mode == "hyp_hit_14 (MVP)":
        if not current_enabled:
            if st.button("🚀 Enable MVP Strategy"):
                st.session_state.deployment.enable_mvp(rollout_percentage=1, approved_by='live_player')
                st.success("MVP Strategy enabled!")
                st.rerun()
    else:
        if current_enabled:
            if st.button("↩️ Revert to BasicStrategy"):
                st.session_state.deployment.disable_mvp(reason='player_choice', approved_by='live_player')
                st.success("Reverted to BasicStrategy")
                st.rerun()

    st.markdown("---")

    # Game stats
    st.header("📊 Session Stats")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Hands Played", st.session_state.hands_played)
        st.metric("Wins", st.session_state.wins)
    with col2:
        st.metric("Losses", st.session_state.losses)
        st.metric("Pushes", st.session_state.pushes)

    if st.session_state.hands_played > 0:
        win_rate = st.session_state.wins / (st.session_state.wins + st.session_state.losses) if (st.session_state.wins + st.session_state.losses) > 0 else 0
        st.metric("Win Rate", f"{win_rate:.1%}")
        st.metric("Total Payout", f"${st.session_state.total_payout:.2f}")

    st.markdown("---")

    # Feature flag status
    st.header("🚩 Feature Flag Status")
    deployment_state = st.session_state.deployment.get_current_state()
    flag = deployment_state['feature_flag']

    col1, col2 = st.columns(2)
    with col1:
        status = "🟢 ENABLED" if flag['enabled'] else "🔴 DISABLED"
        st.markdown(f"**Status:** {status}")
    with col2:
        st.markdown(f"**Strategy:** {flag['strategy_name']}")

    if st.session_state.hands_played > 0:
        st.markdown(f"**Rollback Count:** {deployment_state['rollback_count']}")

    st.markdown("---")

    # Reset session
    if st.button("🔄 Reset Session"):
        st.session_state.hands_played = 0
        st.session_state.wins = 0
        st.session_state.losses = 0
        st.session_state.pushes = 0
        st.session_state.total_payout = 0.0
        st.success("Session reset!")

# Main content
tabs = st.tabs(["🎮 Play Live", "📈 Performance", "📊 Monitoring", "📋 Info"])

with tabs[0]:
    st.header("Play Blackjack")

    col1, col2, col3 = st.columns(3)

    with col1:
        hands_to_play = st.number_input("Hands to play", min_value=1, max_value=100, value=10, step=1)

    with col2:
        show_strategy = st.checkbox("Show strategy recommendations", value=True)

    with col3:
        show_details = st.checkbox("Show hand details", value=False)

    if st.button("▶️ Play Hands", type="primary", use_container_width=True):
        with st.spinner(f"🎲 Playing {hands_to_play} hands..."):
            try:
                # Play hands and get stats
                stats = st.session_state.game.play_session(
                    num_hands=hands_to_play,
                    deployment=st.session_state.deployment,
                    monitoring_interval=10 if hands_to_play >= 10 else hands_to_play
                )

                # Update session state
                st.session_state.hands_played += stats['hands_played']
                st.session_state.wins += stats['wins']
                st.session_state.losses += stats['losses']
                st.session_state.pushes += stats['pushes']
                st.session_state.total_payout += stats['total_payout']

                # Display results
                st.markdown("---")
                st.success(f"✅ Completed {stats['hands_played']} hands!")

                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("This Round Wins", stats['wins'])
                with col2:
                    st.metric("This Round Losses", stats['losses'])
                with col3:
                    st.metric("This Round Pushes", stats['pushes'])
                with col4:
                    st.metric("Round Win Rate", f"{stats['win_rate']:.1%}")

                # Show details if requested
                if show_details:
                    st.markdown("**Detailed Round Stats:**")
                    st.json({
                        'deck_utilization': f"{stats['deck_utilization']:.1%}",
                        'avg_payout': f"{stats['avg_payout']:.3f}",
                        'total_payout': f"${stats['total_payout']:.2f}"
                    })

                # Show strategy info if enabled
                if show_strategy:
                    st.markdown("---")
                    deployment_state = st.session_state.deployment.get_current_state()
                    flag = deployment_state['feature_flag']

                    if flag['enabled']:
                        st.info(f"""
                        **Current Strategy:** {flag['strategy_name']}

                        This is the MVP strategy being tested for a +9.94% improvement over BasicStrategy.
                        """)
                    else:
                        st.info("""
                        **Current Strategy:** BasicStrategy (Baseline)

                        Industry-standard strategy with ~45% win rate.
                        """)

                st.rerun()

            except Exception as e:
                st.error(f"Error playing hands: {str(e)}")

with tabs[1]:
    st.header("Performance Analysis")

    if st.session_state.hands_played == 0:
        st.info("Play some hands first to see performance metrics")
    else:
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total Hands", st.session_state.hands_played)

        with col2:
            win_rate = st.session_state.wins / (st.session_state.wins + st.session_state.losses) if (st.session_state.wins + st.session_state.losses) > 0 else 0
            st.metric("Win Rate", f"{win_rate:.1%}")

        with col3:
            st.metric("Total Winnings", f"${st.session_state.total_payout:.2f}")

        # Get monitoring metrics from database
        try:
            with sqlite3.connect('automation/deployment/phase1a_state.db') as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT hands_played, ROUND(win_rate * 100, 2), ROUND(fp_rate * 100, 2), regression_detected
                    FROM monitoring_metrics
                    ORDER BY timestamp DESC
                    LIMIT 20
                """)
                metrics = cursor.fetchall()

                if metrics:
                    st.markdown("**Recent Monitoring Records:**")

                    # Create a simple table
                    metric_data = {
                        'Hands': [m[0] for m in metrics],
                        'Win Rate': [f"{m[1]:.1f}%" for m in metrics],
                        'FP Rate': [f"{m[2]:.1f}%" for m in metrics],
                        'Regression': ['⚠️ YES' if m[3] else '✅ NO' for m in metrics]
                    }

                    st.dataframe(metric_data, use_container_width=True)
        except Exception as e:
            st.warning(f"Could not load monitoring metrics: {str(e)}")

with tabs[2]:
    st.header("Regression Monitoring")

    try:
        with sqlite3.connect('automation/deployment/phase1a_state.db') as conn:
            # Monitoring metrics
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM monitoring_metrics")
            metric_count = cursor.fetchone()[0]

            # Rollback events
            cursor.execute("SELECT COUNT(*) FROM rollback_events")
            rollback_count = cursor.fetchone()[0]

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Monitoring Records", metric_count)
            with col2:
                st.metric("Rollback Events", rollback_count)
            with col3:
                deployment_state = st.session_state.deployment.get_current_state()
                st.metric("Current Rollbacks", deployment_state['rollback_count'])

            # Show rollback history if any
            if rollback_count > 0:
                st.markdown("---")
                st.subheader("Rollback History")

                cursor.execute("""
                    SELECT trigger_reason, executed_at
                    FROM rollback_events
                    ORDER BY executed_at DESC
                    LIMIT 10
                """)

                rollbacks = cursor.fetchall()
                for reason, timestamp in rollbacks:
                    st.warning(f"**{reason}** - {timestamp}")
            else:
                st.success("✅ No rollbacks - System operating smoothly!")

    except Exception as e:
        st.error(f"Error loading monitoring data: {str(e)}")

with tabs[3]:
    st.header("About Blackjack Live Player")

    st.markdown("""
    ### 🎯 How It Works

    **Blackjack Live Player** provides an interactive interface to:
    1. **Play Live Hands** - Execute Blackjack games with real strategy selection
    2. **Test Strategies** - Compare BasicStrategy vs MVP (hyp_hit_14) in real-time
    3. **Monitor Performance** - Track win rates, regression detection, and rollback events
    4. **View Metrics** - Access detailed monitoring data from Phase 1a MVP testing

    ### 📊 Strategies

    **BasicStrategy (Baseline)**
    - Industry-standard approach
    - Expected win rate: ~45%
    - Conservative, proven strategy

    **hyp_hit_14 (MVP)**
    - Experimental optimization: Always hit on 14 vs dealer 10
    - Expected win rate: ~49.4% (+9.94% improvement)
    - Feature flag controlled, auto-rollback on regression

    ### 🚩 Regression Guards

    The system automatically rolls back the MVP strategy if:
    - Win rate drops below 40%
    - False positive rate exceeds 15%
    - Rollback executes in <1 second

    ### 📈 Live Metrics

    Every 10 hands, the system records:
    - Current win rate
    - False positive rate
    - Effect size (Cohen's d)
    - P-value (statistical significance)
    - Regression detection status

    ### 🔄 Feature Flag System

    Strategy selection is controlled by a SQLite database feature flag:
    - Real-time toggle capability
    - Atomic changes (all-or-nothing)
    - Complete history tracking
    - Learning signal integration for Phase 2
    """)

    st.markdown("---")
    st.markdown("*Built with ❤️ using AiCan 2.0 Dev Scientific Method*")

# Footer
st.markdown("---")
st.caption("AiCan 2.0 Blackjack Live Player | Real-time MVP Strategy Testing")
