"""Colored terminal logger for pipeline progress."""

import sys
import os
from colorama import init, Fore, Style

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

init(autoreset=True)


def banner(seed_domain: str) -> None:
    """Print the startup banner."""
    print()
    print(f"{Fore.CYAN}{Style.BRIGHT}{'=' * 58}")
    print(f"  *  Automated Outreach Pipeline")
    print(f"     Seed Domain: {Fore.WHITE}{seed_domain}")
    print(f"{Fore.CYAN}{'=' * 58}{Style.RESET_ALL}")
    print()


def stage_start(stage_num: int, total: int, description: str) -> None:
    """Print stage header."""
    print(f"{Fore.CYAN}{Style.BRIGHT}[Stage {stage_num}/{total}]{Style.RESET_ALL} {description}")


def success(message: str) -> None:
    """Print a green success message."""
    print(f"  {Fore.GREEN}[OK] {message}{Style.RESET_ALL}")


def warning(message: str) -> None:
    """Print a yellow warning message."""
    print(f"  {Fore.YELLOW}[!] {message}{Style.RESET_ALL}")


def error(message: str) -> None:
    """Print a red error message."""
    print(f"  {Fore.RED}[X] {message}{Style.RESET_ALL}")


def info(message: str) -> None:
    """Print a blue info message."""
    print(f"  {Fore.BLUE}-> {message}{Style.RESET_ALL}")


def detail(message: str) -> None:
    """Print a dim detail message."""
    print(f"    {Style.DIM}{message}{Style.RESET_ALL}")


def checkpoint_banner(total_contacts: int) -> None:
    """Print the safety checkpoint banner before email sending."""
    print()
    print(f"{Fore.YELLOW}{Style.BRIGHT}{'=' * 58}")
    print(f"  !!  SAFETY CHECKPOINT")
    print(f"      Ready to send {Fore.WHITE}{total_contacts}{Fore.YELLOW} personalized outreach emails")
    print(f"{'=' * 58}{Style.RESET_ALL}")
    print()


def final_summary(sent: int, failed: int, output_file: str) -> None:
    """Print the final run summary."""
    print()
    print(f"{Fore.GREEN}{Style.BRIGHT}{'=' * 58}")
    print(f"  *  Pipeline Complete")
    print(f"     Sent: {Fore.WHITE}{sent}{Fore.GREEN}  |  Failed: {Fore.WHITE}{failed}")
    print(f"     Results: {Fore.WHITE}{output_file}")
    print(f"{Fore.GREEN}{'=' * 58}{Style.RESET_ALL}")
    print()
