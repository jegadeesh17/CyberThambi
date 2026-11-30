import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiProvider } from "./api/ApiProvider";
import { createMockClient } from "./api/mockClient";
import type { ApiClient, CheckResult } from "./api/types";
import { App } from "./App";
import samples from "./samples.json";
import {
  LEVEL_WORD,
  NOTICE_TEXT,
  S_CALL_1930,
  S_CALL_FAMILY,
  S_CHECK,
  S_CHECK_AGAIN,
  S_CONSENT,
  S_EXAMPLES,
  S_NO_KEY,
  S_OK,
  S_REPORT,
  S_TYPE_HERE,
} from "./texts";

const played = vi.hoisted(() => ({ calls: [] as { headlineVisible: boolean }[] }));

vi.mock("./lib/audio", () => ({
  stopAudio: vi.fn(),
  playBase64: vi.fn(async () => {
    played.calls.push({ headlineVisible: document.querySelector(".verdict__headline") !== null });
    return true;
  }),
}));

const FAST = { latencyMs: 0 };
const SPEAKING = { ...FAST, speakEnabled: true };

function renderApp(client: ApiClient = createMockClient(FAST), search = "") {
  window.history.pushState({}, "", `/${search}`);
  return render(
    <ApiProvider client={client}>
      <App />
    </ApiProvider>,
  );
}

function withConsent() {
  localStorage.setItem("cyberThambi.consent", "1");
}

async function typeAndCheck(user: ReturnType<typeof userEvent.setup>, text: string) {
  // Paste rather than type: "[" is a key-modifier in user-event's typing syntax.
  await user.click(screen.getByLabelText(S_TYPE_HERE));
  await user.paste(text);
  await user.click(screen.getByRole("button", { name: S_CHECK }));
}

beforeEach(() => {
  played.calls.length = 0;
});

describe("first open", () => {
  it("AC-01 shows the consent text and exactly one OK button on a new device", () => {
    renderApp();
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText(S_CONSENT)).toBeInTheDocument();
    expect(within(dialog).getAllByRole("button")).toHaveLength(1);
  });

  it("AC-02 and AC-03 hides the notice after OK and does not bring it back on reload", async () => {
    const user = userEvent.setup();
    const first = renderApp();
    await user.click(screen.getByRole("button", { name: S_OK }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(localStorage.getItem("cyberThambi.consent")).toBe("1");

    first.unmount();
    renderApp();
    expect(screen.queryByText(S_CONSENT)).not.toBeInTheDocument();
  });
});

describe("typed check", () => {
  it("AC-13 keeps Check disabled for an empty or blank box", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    const check = screen.getByRole("button", { name: S_CHECK });
    expect(check).toBeDisabled();
    await user.type(screen.getByLabelText(S_TYPE_HERE), "   ");
    expect(check).toBeDisabled();
  });

  it("AC-11 and AC-16 shows the verdict with level, headline, chips, advice and call links", async () => {
    withConsent();
    const user = userEvent.setup();
    const client = createMockClient(FAST);
    const checkText = vi.spyOn(client, "checkText");
    renderApp(client);

    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    const card = await screen.findByRole("article");

    expect(checkText).toHaveBeenCalledTimes(1);
    expect(within(card).getByRole("heading", { level: 2 })).toHaveTextContent(LEVEL_WORD.danger);
    const result: CheckResult = await client.checkText("CBI officer digital arrest anuppunga paisa");
    expect(within(card).getByText(result.verdict!.headline_ta)).toBeInTheDocument();
    for (const sign of result.verdict!.signs) expect(within(card).getByText(sign)).toBeInTheDocument();
    for (const line of result.verdict!.advice_ta) expect(within(card).getByText(line)).toBeInTheDocument();
    expect(within(card).getByRole("link", { name: new RegExp(S_CALL_1930) })).toHaveAttribute(
      "href",
      "tel:1930",
    );
    expect(within(card).getByRole("link", { name: new RegExp(S_REPORT.slice(0, 18)) })).toHaveAttribute(
      "href",
      "https://cybercrime.gov.in",
    );
    expect(within(card).getByRole("button", { name: new RegExp(S_CALL_FAMILY) })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: S_CHECK_AGAIN })).toBeInTheDocument();
  });

  it("AC-15 uses a distinct style class per level", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    await typeAndCheck(user, "CBI digital arrest otp anuppunga");
    expect(await screen.findByRole("article")).toHaveClass("verdict--danger");
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent(LEVEL_WORD.danger);

    await user.clear(screen.getByRole("textbox"));
    await user.click(screen.getByRole("textbox"));
    await user.paste(samples[1].text);
    await user.click(screen.getByRole("button", { name: S_CHECK_AGAIN }));
    await waitFor(() => expect(screen.getByRole("article")).toHaveClass("verdict--suspicious"));
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent(LEVEL_WORD.suspicious);

    await user.clear(screen.getByRole("textbox"));
    await user.click(screen.getByRole("textbox"));
    await user.paste(samples[3].text);
    await user.click(screen.getByRole("button", { name: S_CHECK_AGAIN }));
    await waitFor(() => expect(screen.getByRole("article")).toHaveClass("verdict--not_sure"));
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent(LEVEL_WORD.not_sure);
  });
});

describe("verdict audio", () => {
  it("AC-14 renders the written verdict before any audio plays", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp(createMockClient(SPEAKING));
    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    await screen.findByRole("article");
    await waitFor(() => expect(played.calls).toHaveLength(1));
    expect(played.calls[0].headlineVisible).toBe(true);
  });

  it("AC-17 offers a replay button when audio exists", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp(createMockClient(SPEAKING));
    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    await screen.findByRole("article");
    expect(screen.getByRole("button", { name: /கேளுங்கள்/ })).toBeInTheDocument();
  });

  it("AC-18 plays nothing and shows no replay button when audio is null", async () => {
    withConsent();
    const user = userEvent.setup();
    // Keyless: the mock returns audio_base64 null and the screen never asks to speak.
    renderApp(createMockClient({ ...SPEAKING, voiceEnabled: false }));
    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    const card = await screen.findByRole("article");
    expect(within(card).getByRole("heading", { level: 2 })).toHaveTextContent(LEVEL_WORD.danger);
    expect(played.calls).toHaveLength(0);
    expect(within(card).queryByRole("button", { name: /கேளுங்கள்/ })).not.toBeInTheDocument();
  });

  it("falls back to speak() when the check response has no audio, after the text is shown", async () => {
    withConsent();
    const user = userEvent.setup();
    const client = createMockClient(SPEAKING);
    const original = client.checkText.bind(client);
    client.checkText = async (text) => ({ ...(await original(text)), audio_base64: null });
    const speak = vi.spyOn(client, "speak");
    renderApp(client);
    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    await screen.findByRole("article");
    await waitFor(() => expect(speak).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(played.calls).toHaveLength(1));
    expect(played.calls[0].headlineVisible).toBe(true);
  });
});

describe("text-only verdict", () => {
  it("AC-18 shows the text verdict only when speak_enabled is false: no speak request, no audio, no replay button", async () => {
    withConsent();
    const user = userEvent.setup();
    const client = createMockClient(FAST);
    expect((await client.getConfig()).speak_enabled).toBe(false);
    const speak = vi.spyOn(client, "speak");
    // Even if a response carried audio, a server that is not speaking must stay silent.
    const original = client.checkText.bind(client);
    client.checkText = async (text) => ({ ...(await original(text)), audio_base64: "QUJD" });
    renderApp(client);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /பேசு/ })).not.toHaveAttribute("aria-disabled", "true"),
    );

    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    const card = await screen.findByRole("article");
    expect(within(card).getByRole("heading", { level: 2 })).toHaveTextContent(LEVEL_WORD.danger);
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(speak).not.toHaveBeenCalled();
    expect(played.calls).toHaveLength(0);
    expect(within(card).queryByRole("button", { name: /கேளுங்கள்/ })).not.toBeInTheDocument();
    expect(screen.queryByText(NOTICE_TEXT.voice_down)).not.toBeInTheDocument();
  });

  it("AC-18 keeps the mic available when voice is on and speaking is off", async () => {
    withConsent();
    renderApp(createMockClient(FAST));
    const mic = await screen.findByRole("button", { name: /பேசு/ });
    await waitFor(() => expect(mic).not.toHaveAttribute("aria-disabled", "true"));
    expect(screen.queryByText(S_NO_KEY)).not.toBeInTheDocument();
  });
});

describe("unclear input", () => {
  it("AC-26 shows the more-detail notice and still shows the verdict for two words", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    await typeAndCheck(user, "OTP kettanga");
    expect(await screen.findByText(NOTICE_TEXT.more_detail)).toBeInTheDocument();
    expect(screen.getByRole("article")).toBeInTheDocument();
  });

  it("AC-67 shows a notice, not a blank screen, when the API reports an error", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    await typeAndCheck(user, "something odd [error] happened here");
    expect(await screen.findByText(NOTICE_TEXT.error)).toBeInTheDocument();
    expect(screen.queryByRole("article")).not.toBeInTheDocument();
  });

  it("AC-28 lets the user type and get a full verdict after a voice-down notice", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp(createMockClient(SPEAKING));
    await typeAndCheck(user, "hello [voice-down] there friend");
    expect(await screen.findByText(NOTICE_TEXT.voice_down)).toBeInTheDocument();
    expect(screen.getByRole("article")).toBeInTheDocument();
  });
});

describe("examples", () => {
  it("AC-29 and AC-30 lists the four samples, and tapping one fills the box and runs the check", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    await user.click(screen.getByRole("button", { name: S_EXAMPLES }));
    const items = within(screen.getByRole("list")).getAllByRole("button");
    expect(items).toHaveLength(4);

    await user.click(items[0]);
    expect(screen.getByRole("textbox")).toHaveValue(samples[0].text);
    expect(await screen.findByRole("article")).toHaveClass("verdict--danger");
  });

  it("AC-32 hides the examples row with ?demo=off", () => {
    withConsent();
    renderApp(createMockClient(FAST), "?demo=off");
    expect(screen.queryByRole("button", { name: S_EXAMPLES })).not.toBeInTheDocument();
  });
});

describe("keyless mode", () => {
  it("AC-35 shows the no-key message on the mic and does not start recording", async () => {
    withConsent();
    const user = userEvent.setup();
    const getUserMedia = vi.fn();
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });
    renderApp(createMockClient({ ...FAST, voiceEnabled: false }));

    expect(await screen.findByText(S_NO_KEY)).toBeInTheDocument();
    const mic = screen.getByRole("button", { name: new RegExp(S_NO_KEY.slice(0, 12)) });
    expect(mic).toHaveAttribute("aria-disabled", "true");
    await user.click(mic);
    expect(getUserMedia).not.toHaveBeenCalled();
  });
});

describe("family number", () => {
  it("AC-22 opens the setup instead of dialling when no number is saved", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    const card = await screen.findByRole("article");
    await user.click(within(card).getByRole("button", { name: new RegExp(S_CALL_FAMILY) }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("AC-19 and AC-21 saves a valid number and dials it afterwards", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    await typeAndCheck(user, "CBI officer digital arrest anuppunga paisa");
    const card = await screen.findByRole("article");
    await user.click(within(card).getByRole("button", { name: new RegExp(S_CALL_FAMILY) }));

    const dialog = screen.getByRole("dialog");
    await user.type(within(dialog).getByLabelText(/பெயர்/), "Karthik");
    await user.type(within(dialog).getByLabelText(/மொபைல்/), "98765 43210");
    await user.click(within(dialog).getByRole("button", { name: /சேமி/ }));

    expect(JSON.parse(localStorage.getItem("cyberThambi.family")!)).toEqual({
      name: "Karthik",
      number: "+919876543210",
    });
    const link = within(await screen.findByRole("article")).getByRole("link", {
      name: new RegExp(S_CALL_FAMILY),
    });
    expect(link).toHaveAttribute("href", "tel:+919876543210");
    expect(link).toHaveTextContent("Karthik");
  });

  it("AC-20 blocks a number starting with 5 and shows an error", async () => {
    withConsent();
    const user = userEvent.setup();
    renderApp();
    await user.click(screen.getByRole("button", { name: /குடும்ப எண்ணை/ }));
    const dialog = screen.getByRole("dialog");
    await user.type(within(dialog).getByLabelText(/பெயர்/), "Karthik");
    await user.type(within(dialog).getByLabelText(/மொபைல்/), "5876543210");
    await user.click(within(dialog).getByRole("button", { name: /சேமி/ }));

    expect(within(dialog).getByText(/10 இலக்க/)).toBeInTheDocument();
    expect(localStorage.getItem("cyberThambi.family")).toBeNull();
  });
});
