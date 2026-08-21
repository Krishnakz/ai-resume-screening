const resumeFiles =
    document.getElementById("resumeFiles");

const fileList =
    document.getElementById("fileList");

const analyzeBtn =
    document.getElementById("analyzeBtn");

const jobDescription =
    document.getElementById("jobDescription");

const results =
    document.getElementById("results");

const loading =
    document.getElementById("loading");

const buttonText =
    document.getElementById("buttonText");


/* ESCAPE HTML */

function escapeHTML(value) {

    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


/* FILE UPLOAD */

resumeFiles.addEventListener("change", () => {

    fileList.innerHTML = "";

    const files =
        resumeFiles.files;

    for (let i = 0; i < files.length; i++) {

        const file =
            files[i];

        const fileItem =
            document.createElement("div");

        fileItem.className =
            "file-item";

        fileItem.innerHTML = `
            <span>📄</span>

            <span>
                ${escapeHTML(file.name)}
            </span>
        `;

        fileList.appendChild(fileItem);
    }

});


/* ANALYZE */

analyzeBtn.addEventListener(
    "click",
    async () => {

        const job =
            jobDescription.value.trim();

        const files =
            resumeFiles.files;


        if (!job) {

            alert(
                "Please enter a job description."
            );

            jobDescription.focus();

            return;
        }


        if (files.length === 0) {

            alert(
                "Please upload at least one resume."
            );

            return;
        }


        const formData =
            new FormData();

        formData.append(
            "job_description",
            job
        );


        for (
            let i = 0;
            i < files.length;
            i++
        ) {

            formData.append(
                "resumes",
                files[i]
            );

        }


        loading.classList.remove(
            "hidden"
        );

        results.innerHTML = "";

        analyzeBtn.disabled = true;

        buttonText.textContent =
            "AI is analyzing...";


        try {

            const response =
                await fetch(
                    "/analyze",
                    {
                        method: "POST",

                        body: formData
                    }
                );


            const data =
                await response.json();


            loading.classList.add(
                "hidden"
            );

            analyzeBtn.disabled =
                false;

            buttonText.textContent =
                "Analyze & Rank Candidates";


            if (!data.success) {

                results.innerHTML = `
                    <div class="error">
                        ${escapeHTML(
                            data.error ||
                            "Analysis failed."
                        )}
                    </div>
                `;

                return;
            }


            displayResults(
                data.candidates || []
            );

        }

        catch (error) {

            console.error(error);

            loading.classList.add(
                "hidden"
            );

            analyzeBtn.disabled =
                false;

            buttonText.textContent =
                "Analyze & Rank Candidates";


            results.innerHTML = `
                <div class="error">
                    Something went wrong.
                    Please check the server and try again.
                </div>
            `;

        }

    }
);


/* CREATE TAGS */

function createTags(
    items,
    className = ""
) {

    if (
        !items ||
        items.length === 0
    ) {

        return `
            <span class="empty-text">
                No information available
            </span>
        `;
    }


    return items
        .map(
            item => `
                <span class="tag ${className}">
                    ${escapeHTML(item)}
                </span>
            `
        )
        .join("");

}


/* CREATE LIST */

function createList(items) {

    if (
        !items ||
        items.length === 0
    ) {

        return `
            <p class="empty-text">
                No information available
            </p>
        `;
    }


    return `
        <ul>

            ${items
                .map(
                    item => `
                        <li>
                            ${escapeHTML(item)}
                        </li>
                    `
                )
                .join("")
            }

        </ul>
    `;
}


/* DISPLAY RESULTS */

function displayResults(candidates) {

    if (candidates.length === 0) {

        results.innerHTML = `
            <div class="error">
                No valid candidates were found.
            </div>
        `;

        return;
    }


    results.innerHTML = `

        <div class="results-header">

            <div class="results-title">

                <p class="section-label">
                    AI ANALYSIS COMPLETE
                </p>

                <h2>
                    Candidate Ranking
                </h2>

                <p>
                    Candidates ranked based on job compatibility.
                </p>

            </div>


            <div class="total-badge">

                ${candidates.length}
                Candidate${candidates.length > 1 ? "s" : ""}

            </div>

        </div>

    `;


    candidates.forEach(
        (candidate, index) => {

            const score =
                Math.max(
                    0,
                    Math.min(
                        100,
                        Number(
                            candidate.overall_score
                        ) || 0
                    )
                );


            const card =
                document.createElement("article");

            card.className =
                "result-card";

            card.style.animationDelay =
                `${index * 0.1}s`;


            card.innerHTML = `

                <!-- HEADER -->

                <div class="result-header">

                    <div>

                        <span class="rank-label">

                            RANK #${escapeHTML(
                                candidate.rank ||
                                index + 1
                            )}

                        </span>


                        <h3>

                            ${escapeHTML(
                                candidate.candidate_name ||
                                "Unknown Candidate"
                            )}

                        </h3>


                        <small>

                            📄
                            ${escapeHTML(
                                candidate.filename ||
                                "Resume"
                            )}

                        </small>

                    </div>


                    <div class="score-wrapper">

                        <div
                            class="score-circle"
                            style="--score: ${score}">

                            <div class="score">

                                ${score}%

                            </div>

                        </div>

                    </div>

                </div>


                <!-- SCORE BREAKDOWN -->

                <div class="scores">

                    <div class="score-box">

                        <span>
                            ⚡ Skills Match
                        </span>

                        <strong>

                            ${escapeHTML(
                                candidate.skills_score ?? 0
                            )}%

                        </strong>

                    </div>


                    <div class="score-box">

                        <span>
                            💼 Experience
                        </span>

                        <strong>

                            ${escapeHTML(
                                candidate.experience_score ?? 0
                            )}%

                        </strong>

                    </div>


                    <div class="score-box">

                        <span>
                            🎓 Education
                        </span>

                        <strong>

                            ${escapeHTML(
                                candidate.education_score ?? 0
                            )}%

                        </strong>

                    </div>

                </div>


                <!-- ANALYSIS GRID -->

                <div class="result-grid">


                    <div class="result-section">

                        <h4>
                            ✓ Matching Skills
                        </h4>

                        <div class="tags">

                            ${createTags(
                                candidate.matching_skills
                            )}

                        </div>

                    </div>


                    <div class="result-section">

                        <h4>
                            ⚠ Missing Skills
                        </h4>

                        <div class="tags">

                            ${createTags(
                                candidate.missing_skills,
                                "missing"
                            )}

                        </div>

                    </div>


                    <div class="result-section">

                        <h4>
                            💪 Candidate Strengths
                        </h4>

                        ${createList(
                            candidate.strengths
                        )}

                    </div>


                    <div class="result-section">

                        <h4>
                            🤖 AI Recommendation
                        </h4>

                        <p>

                            ${escapeHTML(
                                candidate.recommendation ||
                                "No recommendation available."
                            )}

                        </p>

                    </div>


                    <div class="result-section full">

                        <h4>
                            ✨ AI Summary
                        </h4>

                        <p>

                            ${escapeHTML(
                                candidate.summary ||
                                "No summary available."
                            )}

                        </p>

                    </div>


                </div>

            `;


            results.appendChild(card);

        }
    );


    results.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

}