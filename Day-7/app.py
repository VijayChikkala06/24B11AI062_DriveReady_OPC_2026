from uuid import uuid4

from groq import APIError
from langgraph.types import Command

from graph import graph


def main():
    print("Recruiter desk | Enter a candidate ID, skill and interview question.")
    while True:
        message = input("\nRecruiter (or quit): ").strip()
        if message.lower() == "quit":
            return
        if not message:
            continue
        config = {"configurable": {"thread_id": uuid4().hex}}
        try:
            paused = graph.invoke({"message": message}, config)
            prompt = paused["__interrupt__"][0].value
            draft = prompt["draft"]
            print(f"\nHR manager | Candidate {draft['candidate_id']} | {draft['skill']}")
            print(draft["interview_question"])
            decision = input(prompt["question"] + " (yes/no): ").strip().lower()
            while decision not in {"yes", "y", "no", "n"}:
                decision = input("Enter yes or no: ").strip().lower()
            result = graph.invoke(Command(resume=decision), config)
            print(result["reply"])
        except (ValueError, OSError, APIError) as error:
            print("Request could not be completed.", error)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nRecruiter desk closed.")
