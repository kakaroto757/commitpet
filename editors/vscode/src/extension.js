// CommitPet para VS Code: zero dependências, sem build, sem telemetria.
const vscode = require('vscode');
const { execFile } = require('child_process');
const path = require('path');
const fs = require('fs');
const crypto = require('crypto');

const SEVERITY = {
  bug: vscode.DiagnosticSeverity.Error,
  risco: vscode.DiagnosticSeverity.Warning,
  aviso: vscode.DiagnosticSeverity.Information,
};

let diagnostics;
let statusBar;
let output;
let catPanel;
let lastPayload;

function activate(context) {
  diagnostics = vscode.languages.createDiagnosticCollection('commitpet');
  output = vscode.window.createOutputChannel('CommitPet');
  statusBar = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
  statusBar.text = '$(heart) CommitPet';
  statusBar.tooltip = 'Clique para ver o gato';
  statusBar.command = 'commitpet.showCat';
  statusBar.show();

  context.subscriptions.push(
    diagnostics,
    output,
    statusBar,
    vscode.commands.registerCommand('commitpet.showCat', showCat),
    vscode.commands.registerCommand('commitpet.reviewFile', reviewFile),
    vscode.commands.registerCommand('commitpet.reviewWorkspace', reviewWorkspace),
    vscode.commands.registerCommand('commitpet.showPet', showPet),
    vscode.commands.registerCommand('commitpet.watchPet', watchPet),
    vscode.commands.registerCommand('commitpet.pet', petThePet)
  );
}

function deactivate() {}

function workspacePath() {
  const folders = vscode.workspace.workspaceFolders;
  return folders && folders.length ? folders[0].uri.fsPath : undefined;
}

function executableParts() {
  const configured = vscode.workspace.getConfiguration('commitpet').get('executable', 'commitpet');
  const parts = String(configured).trim().split(/\s+/).filter(Boolean);
  return parts.length ? parts : ['commitpet'];
}

function runCommitpet(args, cwd) {
  const [command, ...baseArgs] = executableParts();
  return new Promise((resolve, reject) => {
    execFile(
      command,
      [...baseArgs, ...args],
      { cwd, maxBuffer: 10 * 1024 * 1024, windowsHide: true },
      (error, stdout, stderr) => {
        if (error && error.code === 'ENOENT') {
          reject(
            new Error(
              'CommitPet não encontrado. Instale com "pipx install git+https://github.com/kakaroto757/commitpet.git" ou configure "commitpet.executable".'
            )
          );
          return;
        }
        resolve({ code: error ? error.code : 0, stdout, stderr });
      }
    );
  });
}

function parseJson(text) {
  try {
    return JSON.parse(String(text).trim());
  } catch (error) {
    return undefined;
  }
}

async function reviewFile() {
  const editor = vscode.window.activeTextEditor;
  if (!editor || editor.document.uri.scheme !== 'file') {
    vscode.window.showInformationMessage('Abra um arquivo para o CommitPet farejar.');
    return;
  }
  const file = editor.document.uri.fsPath;
  const cwd = workspacePath() || path.dirname(file);
  await review([file], cwd);
}

async function reviewWorkspace() {
  const cwd = workspacePath();
  if (!cwd) {
    vscode.window.showInformationMessage('Abra uma pasta para revisar o repositório inteiro.');
    return;
  }
  await review([], cwd);
}

async function review(paths, cwd) {
  await vscode.window.withProgress(
    { location: vscode.ProgressLocation.Window, title: 'CommitPet farejando o código...' },
    async () => {
      try {
        const args = ['--repo', cwd, '--no-color', 'review', '--json', ...paths];
        const { stdout } = await runCommitpet(args, cwd);
        const payload = parseJson(stdout);
        if (!payload) {
          output.appendLine(stdout);
          vscode.window.showErrorMessage('O CommitPet devolveu uma resposta inesperada. Veja a saída em "CommitPet".');
          return;
        }
        if (payload.error) {
          vscode.window.showWarningMessage(payload.message || payload.error);
          return;
        }
        lastPayload = payload;
        const summary = publishDiagnostics(payload);
        updateStatusBar(summary);
        postFindings(cwd);
        vscode.window.showInformationMessage(summaryMessage(summary));
      } catch (error) {
        vscode.window.showErrorMessage(error.message);
      }
    }
  );
}

function publishDiagnostics(payload) {
  diagnostics.clear();
  const summary = { files: 0, bug: 0, risco: 0, aviso: 0 };
  for (const file of payload.files || []) {
    summary.files += 1;
    const found = [];
    for (const finding of file.findings || []) {
      summary[finding.severity] = (summary[finding.severity] || 0) + 1;
      const line = Math.max(0, Number(finding.line || 1) - 1);
      const range = new vscode.Range(line, 0, line, Number.MAX_SAFE_INTEGER);
      const severity = SEVERITY[finding.severity] ?? vscode.DiagnosticSeverity.Information;
      const diagnostic = new vscode.Diagnostic(range, finding.message, severity);
      diagnostic.source = 'CommitPet';
      found.push(diagnostic);
    }
    if (found.length) {
      diagnostics.set(vscode.Uri.file(file.path), found);
    }
  }
  return summary;
}

function summaryMessage(summary) {
  if (!summary.files) {
    return 'CommitPet não encontrou arquivos de código para revisar.';
  }
  const counts = `${summary.files} arquivo(s) · ${summary.bug} bug(s) · ${summary.risco} risco(s) · ${summary.aviso} aviso(s)`;
  if (summary.bug || summary.risco) {
    return `CommitPet achou coisas suspeitas: ${counts} - veja o painel Problems.`;
  }
  return `CommitPet: ${counts}. Código cheiroso! 🐾`;
}

function updateStatusBar(summary) {
  if (summary.bug || summary.risco) {
    statusBar.text = `$(bug) CommitPet: ${summary.bug + summary.risco}`;
  } else if (summary.aviso) {
    statusBar.text = `$(warning) CommitPet: ${summary.aviso}`;
  } else {
    statusBar.text = '$(check) CommitPet';
  }
}

function showCat() {
  if (catPanel) {
    catPanel.reveal(vscode.ViewColumn.Beside);
    return;
  }
  catPanel = vscode.window.createWebviewPanel('commitpetCat', 'CommitPet 🐾', vscode.ViewColumn.Beside, {
    enableScripts: true,
    retainContextWhenHidden: true,
  });
  catPanel.onDidDispose(() => {
    catPanel = undefined;
  });
  catPanel.webview.onDidReceiveMessage(async (message) => {
    if (message.type === 'open') {
      await openLocation(message.file, message.line);
    } else if (message.type === 'fix') {
      await fixFinding(message.file, message.line, message.message);
    } else if (message.type === 'review') {
      const cwd = workspacePath();
      if (cwd) {
        await review([], cwd);
      }
    }
  });
  catPanel.webview.html = catHtml();
  const cwd = workspacePath();
  if (cwd) {
    postFindings(cwd);
  }
}

function catHtml() {
  const nonce = crypto.randomBytes(16).toString('hex');
  const htmlPath = path.join(__dirname, '..', 'media', 'cat.html');
  const html = fs.readFileSync(htmlPath, 'utf8');
  return html.replace(/{{nonce}}/g, nonce);
}

function isFixable(message) {
  return /None usando/.test(message) || /except sem tipo/.test(message);
}

function postFindings(cwd) {
  if (!catPanel || !lastPayload) {
    return;
  }
  const payload = {
    summary: lastPayload.summary,
    files: (lastPayload.files || []).map((file) => ({
      path: file.path,
      relPath: path.relative(cwd || '', file.path) || file.path,
      language: file.language,
      findings: (file.findings || []).map((finding) => ({
        ...finding,
        fixable: isFixable(finding.message),
      })),
    })),
  };
  catPanel.webview.postMessage({ type: 'findings', payload });
}

async function openLocation(file, line) {
  const document = await vscode.workspace.openTextDocument(vscode.Uri.file(file));
  const editor = await vscode.window.showTextDocument(document, { preview: true, viewColumn: vscode.ViewColumn.One });
  const position = new vscode.Position(Math.max(0, Number(line) - 1), 0);
  editor.selection = new vscode.Selection(position, position);
  editor.revealRange(new vscode.Range(position, position), vscode.TextEditorRevealType.InCenter);
}

async function fixFinding(file, line, message) {
  const uri = vscode.Uri.file(file);
  const document = await vscode.workspace.openTextDocument(uri);
  const index = Math.max(0, Number(line) - 1);
  if (index >= document.lineCount) {
    vscode.window.showInformationMessage('Essa linha não existe mais - o arquivo mudou.');
    return;
  }
  const original = document.lineAt(index).text;
  let fixed = original;
  if (/None usando/.test(message)) {
    fixed = original.replace(/==\s*None/g, 'is None').replace(/!=\s*None/g, 'is not None');
  } else if (/except sem tipo/.test(message)) {
    fixed = original.replace(/^(\s*)except\s*:/, '$1except Exception:');
  }
  if (fixed === original) {
    vscode.window.showInformationMessage('O gato não achou o que corrigir nesta linha - ela pode já ter mudado.');
    return;
  }
  const edit = new vscode.WorkspaceEdit();
  edit.replace(uri, new vscode.Range(index, 0, index, original.length), fixed);
  await vscode.workspace.applyEdit(edit);
  await document.save();
  vscode.window.showInformationMessage('Corrigido! miau ✔');
  const cwd = workspacePath();
  if (cwd) {
    await review([], cwd);
  }
}

async function showPet() {
  const cwd = workspacePath();
  if (!cwd) {
    vscode.window.showInformationMessage('Abra uma pasta com um repositório git para ver o pet.');
    return;
  }
  try {
    const { stdout } = await runCommitpet(['--repo', cwd, '--no-color'], cwd);
    output.clear();
    output.appendLine(stdout.trimEnd());
    output.show(true);
  } catch (error) {
    vscode.window.showErrorMessage(error.message);
  }
}

function inTerminal(subcommand) {
  const cwd = workspacePath();
  if (!cwd) {
    vscode.window.showInformationMessage('Abra uma pasta com um repositório git primeiro.');
    return;
  }
  const terminal = vscode.window.createTerminal({ name: 'CommitPet', cwd });
  terminal.show();
  terminal.sendText(`${executableParts().join(' ')} --repo "${cwd}" ${subcommand}`, true);
}

function watchPet() {
  inTerminal('watch');
}

function petThePet() {
  inTerminal('pet');
}

module.exports = { activate, deactivate };
