"""Gradio interface for the AI Study & Knowledge Assistant."""
import glob
import time

import gradio as gr

from assistant import ALL_DOCS, Library, answer, practice_questions, summarise

SAMPLES = sorted(glob.glob("documents/*.pdf"))


def choices(library, selected=ALL_DOCS):
    names = list(library.pages)
    return (gr.update(choices=[ALL_DOCS] + names, value=selected),
            gr.update(choices=names, value=names[0] if names else None))


def load(paths, library):
    messages = []
    for path in paths or []:
        try:
            messages.append(f"Loaded {library.add(path)}")
        except ValueError as error:
            messages.append(f"Rejected {error}")
        except Exception as error:
            messages.append(f"Error: {error}")
    return (library, "\n".join(messages), *choices(library))


def start():
    library = Library()
    return load(SAMPLES, library)


def chat(question, shown, history, library, doc):
    question = (question or "").strip()
    if not question:
        return shown, history, ""
    began = time.perf_counter()
    try:
        text, sources = answer(library, question, history, doc)
        if sources:
            text += "\n\n**Sources:** " + "; ".join(f"{d}, page {p}" for d, p in sources)
        text += f"\n\n_{time.perf_counter() - began:.1f} s_"
    except Exception as error:
        text = f"Sorry, something went wrong: {error}"
    shown = shown + [{"role": "user", "content": question},
                     {"role": "assistant", "content": text}]
    return shown, history + [question], ""


def make_summary(library, name):
    try:
        return summarise(library, name)
    except Exception as error:
        return f"Could not summarise: {error}"


def make_quiz(library, name):
    try:
        items = practice_questions(library, name)
    except Exception as error:
        return f"Could not create questions: {error}"
    return "\n\n".join(f"**{n}. {q['question']}**\n\nAnswer: {q['answer']} (page {q['page']})"
                       for n, q in enumerate(items, 1))


with gr.Blocks(title="AI Study Assistant") as demo:
    gr.Markdown("# AI Study & Knowledge Assistant\nAnswers come only from the loaded documents.")
    library = gr.State(None)
    history = gr.State([])
    with gr.Tab("Documents"):
        upload = gr.File(label="Upload PDFs", file_count="multiple", type="filepath")
        status = gr.Textbox(label="Status", lines=5)
    with gr.Tab("Chat"):
        scope = gr.Dropdown(label="Search in", choices=[ALL_DOCS], value=ALL_DOCS)
        window = gr.Chatbot(height=420)
        box = gr.Textbox(label="Question", placeholder="Ask about your notes and press Enter")
        clear = gr.Button("Clear chat")
    with gr.Tab("Summary and practice"):
        picked = gr.Dropdown(label="Document", choices=[])
        with gr.Row():
            summary_button = gr.Button("Summarise")
            quiz_button = gr.Button("Five practice questions")
        output = gr.Markdown()

    demo.load(start, None, [library, status, scope, picked])
    upload.upload(load, [upload, library], [library, status, scope, picked])
    box.submit(chat, [box, window, history, library, scope], [window, history, box])
    # Changing the document scope starts a new chat, so sources never mix.
    reset = lambda: ([], [])
    scope.input(reset, None, [window, history])
    clear.click(reset, None, [window, history])
    summary_button.click(make_summary, [library, picked], output)
    quiz_button.click(make_quiz, [library, picked], output)

if __name__ == "__main__":
    demo.launch()
