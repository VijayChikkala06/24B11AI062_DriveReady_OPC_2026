import logging
from uuid import uuid4

from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from team import graph
from tools import BASE


def main():
    log = logging.getLogger("team")
    log.setLevel(logging.INFO)
    log.addHandler(logging.FileHandler(BASE / "team.log", encoding="utf-8"))
    print("Recruiter desk | Ask about applicants, record a follow-up or request a hiring post.")
    while True:
        message = input("\nHR (or quit): ").strip()
        if message.lower() == "quit":
            return
        if not message:
            continue
        config = {"configurable": {"thread_id": uuid4().hex}, "recursion_limit": 15}
        log.info("Starting request %s", config["configurable"]["thread_id"])
        try:
            result = graph.invoke({"message": message, "done": []}, config)
            if result.get("__interrupt__"):
                payload = result["__interrupt__"][0].value
                draft = payload["draft"]
                print(f"Candidate {draft['candidate_id']} | {draft['skill']} | {draft['interview_question']}")
                answer = input(payload["question"] + " (yes/no): ").strip().lower()
                while answer not in {"yes", "y", "no", "n"}:
                    answer = input("Enter yes or no: ").strip().lower()
                result = graph.invoke(Command(resume=answer), config)
            print(result["reply"])
        except GraphRecursionError:
            log.warning("Graph reached its recursion limit.")
            print("The team reached its step limit. Refer this request to HR.")
        except Exception as error:
            log.error("Request failed (%s)", type(error).__name__)
            print("Request could not be completed:", error)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nRecruiter desk closed.")
