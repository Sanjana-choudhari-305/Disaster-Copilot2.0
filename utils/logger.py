# utils/logger.py

import logging
import streamlit as st
from config.settings import LOG_LEVEL

def setup_logger():
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(message)s",
        filename="disaster_copilot.log",
        filemode="a",
    )

def log_info(msg):
    logging.info(msg)

def log_error(msg, exc=None):
    st.error(f"❌ {msg}")
    if exc:
        logging.exception(msg)
    else:
        logging.error(msg)