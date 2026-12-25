document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const teacherRequiredMessage = document.getElementById(
    "teacher-required-message"
  );
  const teacherAuthButton = document.getElementById("teacher-auth-button");
  const teacherLoginDialog = document.getElementById("teacher-login-dialog");
  const teacherLoginForm = document.getElementById("teacher-login-form");
  const teacherLoginError = document.getElementById("teacher-login-error");
  const cancelTeacherLogin = document.getElementById("cancel-teacher-login");
  const messageDiv = document.getElementById("message");
  let teacherToken = null;

  function authHeaders() {
    return teacherToken ? { Authorization: `Bearer ${teacherToken}` } : {};
  }

  function showMessage(message, type) {
    messageDiv.textContent = message;
    messageDiv.className = type;
    setTimeout(() => messageDiv.classList.add("hidden"), 5000);
  }

  function setTeacherSignedIn(signedIn) {
    signupForm.hidden = !signedIn;
    teacherRequiredMessage.hidden = signedIn;
    teacherAuthButton.textContent = signedIn ? "Teacher Logout" : "Teacher Login";
  }

  async function clearExpiredTeacherSession(response) {
    if (response.status !== 401 || !teacherToken) return;
    teacherToken = null;
    setTeacherSignedIn(false);
    await fetchActivities();
  }

  function addParagraph(parent, label, value) {
    const paragraph = document.createElement("p");
    if (label) {
      const strong = document.createElement("strong");
      strong.textContent = label;
      paragraph.append(strong, ` ${value}`);
    } else {
      paragraph.textContent = value;
    }
    parent.appendChild(paragraph);
  }

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      if (!response.ok) throw new Error("Failed to load activities");
      const activities = await response.json();

      activitiesList.replaceChildren();
      activitySelect.replaceChildren(new Option("-- Select an activity --", ""));

      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const heading = document.createElement("h4");
        heading.textContent = name;
        activityCard.appendChild(heading);

        addParagraph(activityCard, "", details.description);
        addParagraph(activityCard, "Schedule:", details.schedule);

        const spotsLeft =
          details.max_participants - details.participants.length;
        addParagraph(activityCard, "Availability:", `${spotsLeft} spots left`);

        const participantsContainer = document.createElement("div");
        participantsContainer.className = "participants-container";
        if (details.participants.length > 0) {
          const participantsSection = document.createElement("div");
          participantsSection.className = "participants-section";

          const participantsHeading = document.createElement("h5");
          participantsHeading.textContent = "Participants:";
          participantsSection.appendChild(participantsHeading);

          const participantsList = document.createElement("ul");
          participantsList.className = "participants-list";
          details.participants.forEach((email) => {
            const participant = document.createElement("li");
            const participantEmail = document.createElement("span");
            participantEmail.className = "participant-email";
            participantEmail.textContent = email;
            participant.appendChild(participantEmail);

            if (teacherToken) {
              const removeButton = document.createElement("button");
              removeButton.type = "button";
              removeButton.className = "delete-btn";
              removeButton.textContent = "Unregister";
              removeButton.setAttribute(
                "aria-label",
                `Unregister ${email} from ${name}`
              );
              removeButton.addEventListener("click", () =>
                handleUnregister(name, email)
              );
              participant.appendChild(removeButton);
            }
            participantsList.appendChild(participant);
          });
          participantsSection.appendChild(participantsList);
          participantsContainer.appendChild(participantsSection);
        } else {
          addParagraph(participantsContainer, "", "No participants yet");
        }
        activityCard.appendChild(participantsContainer);
        activitiesList.appendChild(activityCard);

        activitySelect.add(new Option(name, name));
      });
    } catch (error) {
      activitiesList.textContent =
        "Failed to load activities. Please try again later.";
      console.error("Error fetching activities:", error);
    }
  }

  async function handleUnregister(activity, email) {
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
          headers: authHeaders(),
        }
      );

      const result = await response.json();
      await clearExpiredTeacherSession(response);
      if (!response.ok) throw new Error(result.detail || "An error occurred");

      showMessage(result.message, "success");
      await fetchActivities();
    } catch (error) {
      showMessage(error.message || "Failed to unregister. Please try again.", "error");
      console.error("Error unregistering:", error);
    }
  }

  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const activity = activitySelect.value;

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/signup?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
          headers: authHeaders(),
        }
      );

      const result = await response.json();
      await clearExpiredTeacherSession(response);
      if (!response.ok) throw new Error(result.detail || "An error occurred");

      showMessage(result.message, "success");
      signupForm.reset();
      await fetchActivities();
    } catch (error) {
      showMessage(error.message || "Failed to sign up. Please try again.", "error");
      console.error("Error signing up:", error);
    }
  });

  teacherAuthButton.addEventListener("click", async () => {
    if (!teacherToken) {
      teacherLoginError.textContent = "";
      teacherLoginDialog.showModal();
      return;
    }

    try {
      const response = await fetch("/auth/logout", {
        method: "POST",
        headers: authHeaders(),
      });
      if (response.status === 401) {
        await clearExpiredTeacherSession(response);
        showMessage("Teacher session expired. Please sign in again.", "error");
        return;
      }
      if (!response.ok) throw new Error("Could not end the teacher session.");

      teacherToken = null;
      setTeacherSignedIn(false);
      await fetchActivities();
      showMessage("Teacher signed out.", "success");
    } catch (error) {
      showMessage(error.message, "error");
      console.error("Error signing out:", error);
    }
  });

  teacherLoginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    teacherLoginError.textContent = "";

    const username = document.getElementById("teacher-username").value;
    const password = document.getElementById("teacher-password").value;
    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Sign-in failed.");

      teacherToken = result.token;
      teacherLoginForm.reset();
      teacherLoginDialog.close();
      setTeacherSignedIn(true);
      await fetchActivities();
      showMessage(`Signed in as ${result.username}.`, "success");
    } catch (error) {
      teacherLoginError.textContent =
        error.message || "Unable to sign in. Please try again.";
      console.error("Error signing in:", error);
    }
  });

  cancelTeacherLogin.addEventListener("click", () => {
    teacherLoginForm.reset();
    teacherLoginError.textContent = "";
    teacherLoginDialog.close();
  });

  fetchActivities();
});
