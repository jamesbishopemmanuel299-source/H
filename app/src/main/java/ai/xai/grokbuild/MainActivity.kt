package ai.xai.grokbuild

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.text.font.FontFamily
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.io.File

private val Ink = Color(0xFF111318)
private val Panel = Color(0xFF1B1F27)
private val Accent = Color(0xFF8B9CFF)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences("grok_build", MODE_PRIVATE)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Accent, background = Ink, surface = Panel)) {
                GrokBuildApp(File(filesDir, "workspace").apply { mkdirs() }, prefs.getString("xai_key", "") ?: "", prefs.getString("github_token", "") ?: "") { key, token -> prefs.edit().putString("xai_key", key).putString("github_token", token).apply() }
            }
        }
    }
}

@Composable
private fun GrokBuildApp(workspace: File, savedKey: String, savedGithubToken: String, onSaveKey: (String, String) -> Unit) {
    var apiKey by remember { mutableStateOf(savedKey) }
    var githubToken by remember { mutableStateOf(savedGithubToken) }
    var githubRepo by remember { mutableStateOf("") }
    var githubBranch by remember { mutableStateOf("main") }
    var githubStatus by remember { mutableStateOf("Connect a GitHub repository to pull and push the current editor file.") }
    var prompt by remember { mutableStateOf("") }
    var answer by remember { mutableStateOf("Welcome to Grok Build for Android. Add your xAI API key in Settings, then ask for code, debugging help, refactors, or explanations.") }
    var busy by remember { mutableStateOf(false) }
    var showSettings by remember { mutableStateOf(false) }
    var model by remember { mutableStateOf("grok-3-latest") }
    var fileName by remember { mutableStateOf("Main.kt") }
    var fileText by remember { mutableStateOf("// Your project file\n") }
    var tab by remember { mutableStateOf(0) }
    var terminalCommand by remember { mutableStateOf("pwd") }
    var terminalOutput by remember { mutableStateOf("Android shell in: ${workspace.absolutePath}") }
    val scope = rememberCoroutineScope()

    Column(Modifier.fillMaxSize().background(Ink).padding(16.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Column {
                Text("GROK BUILD", style = MaterialTheme.typography.titleLarge, color = Color.White)
                Text("AI coding workspace", color = Accent, style = MaterialTheme.typography.labelMedium)
            }
            IconButton(onClick = { showSettings = true }) { Icon(Icons.Default.Settings, "Settings", tint = Color.White) }
        }
        Spacer(Modifier.height(14.dp))
        TabRow(selectedTabIndex = tab, containerColor = Panel) {
            Tab(tab == 0, { tab = 0 }, text = { Text("AI Assistant") })
            Tab(tab == 1, { tab = 1 }, text = { Text("Code Editor") })
            Tab(tab == 2, { tab = 2 }, text = { Text("Terminal") })
            Tab(tab == 3, { tab = 3 }, text = { Text("GitHub") })
        }
        Spacer(Modifier.height(12.dp))
        if (tab == 0) {
            Text("Grok coding assistant", color = Color.White, style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(8.dp))
            Surface(Modifier.weight(1f).fillMaxWidth(), color = Panel, shape = MaterialTheme.shapes.large) {
                Column(Modifier.verticalScroll(rememberScrollState()).padding(14.dp)) {
                    Text(answer, color = Color(0xFFE6E8EF), fontFamily = FontFamily.Monospace)
                    if (busy) { Spacer(Modifier.height(12.dp)); LinearProgressIndicator(Modifier.fillMaxWidth()) }
                }
            }
            Spacer(Modifier.height(10.dp))
            OutlinedTextField(value = prompt, onValueChange = { prompt = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Ask Grok to build or debug code") }, minLines = 3)
            Spacer(Modifier.height(8.dp))
            Button(onClick = {
                if (apiKey.isBlank()) showSettings = true
                else if (prompt.isNotBlank() && !busy) {
                    val question = prompt
                    prompt = ""
                    busy = true
                    scope.launch {
                        answer = try { callGrok(apiKey, model, question, fileName, fileText) }
                        catch (e: Exception) { "Request failed: ${e.message ?: "Unknown error"}. Check your network and xAI API key." }
                        busy = false
                    }
                }
            }, enabled = !busy, modifier = Modifier.fillMaxWidth()) {
                Icon(Icons.Default.AutoAwesome, null); Spacer(Modifier.width(8.dp)); Text(if (busy) "Working…" else "Ask Grok")
            }
        } else if (tab == 1) {
            OutlinedTextField(value = fileName, onValueChange = { fileName = it }, modifier = Modifier.fillMaxWidth(), label = { Text("File name") }, singleLine = true)
            Spacer(Modifier.height(8.dp))
            OutlinedTextField(value = fileText, onValueChange = { fileText = it }, modifier = Modifier.weight(1f).fillMaxWidth(), label = { Text("Source code") }, textStyle = MaterialTheme.typography.bodyMedium.copy(fontFamily = FontFamily.Monospace), minLines = 12)
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(modifier = Modifier.weight(1f), onClick = { try { val f = File(workspace, fileName).canonicalFile; require(f.path.startsWith(workspace.canonicalPath + File.separator)); f.parentFile?.mkdirs(); f.writeText(fileText); answer += "\\nSaved $fileName" } catch (e: Exception) { answer += "\\nSave failed: ${e.message}" } }) { Text("Save file") }
                OutlinedButton(modifier = Modifier.weight(1f), onClick = { try { val f = File(workspace, fileName).canonicalFile; require(f.path.startsWith(workspace.canonicalPath + File.separator)); fileText = if (f.exists()) f.readText() else "" } catch (e: Exception) { answer += "\\nOpen failed: ${e.message}" } }) { Text("Open file") }
            }
            Spacer(Modifier.height(8.dp))
            Button(onClick = { tab = 0; prompt = "Review this file and suggest improvements.\n" + fileName + "\n" + fileText }, modifier = Modifier.fillMaxWidth()) {
                Icon(Icons.Default.Code, null); Spacer(Modifier.width(8.dp)); Text("Ask Grok to review this file")
            }
            Text("Files are saved inside the app-private workspace. Use the Terminal tab for Android shell commands.", color = Color.LightGray, style = MaterialTheme.typography.bodySmall)
        } else if (tab == 2) {
            Text("Embedded Android shell", color = Color.White, style = MaterialTheme.typography.titleMedium)
            Text("Working directory: ${workspace.absolutePath}", color = Color.LightGray, style = MaterialTheme.typography.bodySmall)
            Surface(Modifier.weight(1f).fillMaxWidth(), color = Color(0xFF080A0D), shape = MaterialTheme.shapes.large) {
                Text(terminalOutput, Modifier.verticalScroll(rememberScrollState()).padding(12.dp), color = Color(0xFFB9F5C4), fontFamily = FontFamily.Monospace)
            }
            OutlinedTextField(value = terminalCommand, onValueChange = { terminalCommand = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Command") }, singleLine = true)
            Button(onClick = {
                val command = terminalCommand
                scope.launch { terminalOutput += "\\n\\n$ $command\\n"; try { val result = withContext(Dispatchers.IO) { val p = ProcessBuilder("/system/bin/sh", "-c", command).directory(workspace).redirectErrorStream(true).start(); val out = p.inputStream.bufferedReader().use { it.readText() }; "exit=${p.waitFor()}\\n$out" }; terminalOutput += result } catch (e: Exception) { terminalOutput += "Error: ${e.message}" } }
            }, modifier = Modifier.fillMaxWidth()) { Text("Run command") }
        } else {
            Text("GitHub repository sync", color = Color.White, style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(value = githubRepo, onValueChange = { githubRepo = it }, modifier = Modifier.fillMaxWidth(), label = { Text("owner/repository") }, singleLine = true)
            OutlinedTextField(value = githubBranch, onValueChange = { githubBranch = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Branch") }, singleLine = true)
            Text("Current editor file: $fileName", color = Accent)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(modifier = Modifier.weight(1f), onClick = { scope.launch { githubStatus = try { val result = githubGetFile(githubToken, githubRepo, githubBranch, fileName); fileText = result.first; "Pulled $fileName from GitHub" } catch (e: Exception) { "Pull failed: ${e.message}" } } }) { Text("Pull file") }
                Button(modifier = Modifier.weight(1f), onClick = { scope.launch { githubStatus = try { githubPutFile(githubToken, githubRepo, githubBranch, fileName, fileText); "Pushed $fileName to GitHub" } catch (e: Exception) { "Push failed: ${e.message}" } } }) { Text("Push file") }
            }
            Surface(Modifier.weight(1f).fillMaxWidth(), color = Panel) { Text(githubStatus, Modifier.verticalScroll(rememberScrollState()).padding(12.dp), color = Color.White) }
            Text("Use a fine-grained GitHub token with Contents read/write permission for this repository.", color = Color.LightGray, style = MaterialTheme.typography.bodySmall)
        }
    }
    if (showSettings) {
        AlertDialog(onDismissRequest = { showSettings = false }, title = { Text("xAI API settings") },
            text = {
                Column {
                    Text("Your API key is saved privately on this device. Never share it.")
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(value = apiKey, onValueChange = { apiKey = it }, label = { Text("xAI API key") }, singleLine = true)
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(value = model, onValueChange = { model = it }, label = { Text("Model ID") }, singleLine = true)
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(value = githubToken, onValueChange = { githubToken = it }, label = { Text("GitHub personal access token") }, singleLine = true)
                    Text("Default model: grok-3-latest", style = MaterialTheme.typography.bodySmall)
                }
            },
            confirmButton = { TextButton(onClick = { onSaveKey(apiKey, githubToken); showSettings = false }) { Text("Save") } },
            dismissButton = { TextButton(onClick = { showSettings = false }) { Text("Cancel") } })
    }
}

private suspend fun callGrok(key: String, model: String, prompt: String, fileName: String, fileText: String): String = withContext(Dispatchers.IO) {
    val connection = (URL("https://api.x.ai/v1/chat/completions").openConnection() as HttpURLConnection).apply {
        requestMethod = "POST"
        connectTimeout = 20000
        readTimeout = 90000
        doOutput = true
        setRequestProperty("Authorization", "Bearer $key")
        setRequestProperty("Content-Type", "application/json")
    }
    val system = "You are Grok Build, an expert software engineering agent. Help users write, debug, explain and refactor code. Be precise. When changing code, return complete replacement files in fenced code blocks. You are running in a mobile coding workspace; do not claim to have executed commands or edited files unless a tool actually did so. Current editor file: " + fileName + "\n" + fileText
    val body = JSONObject().put("model", model).put("messages", JSONArray()
        .put(JSONObject().put("role", "system").put("content", system))
        .put(JSONObject().put("role", "user").put("content", prompt)))
        .put("temperature", 0.2).put("stream", false)
    connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
    val status = connection.responseCode
    val stream = if (status in 200..299) connection.inputStream else connection.errorStream
    val response = stream.bufferedReader().use { it.readText() }
    connection.disconnect()
    if (status !in 200..299) throw IllegalStateException("xAI API HTTP $status: " + response.take(500))
    JSONObject(response).getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content")
}


private suspend fun githubGetFile(token: String, repo: String, branch: String, path: String): Pair<String, String> = withContext(Dispatchers.IO) {
    require(token.isNotBlank()) { "Set a GitHub token in Settings." }
    require(repo.matches(Regex("[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"))) { "Repository must be owner/repository." }
    val encodedPath = path.split("/").joinToString("/") { java.net.URLEncoder.encode(it, "UTF-8") }
    val c = (URL("https://api.github.com/repos/$repo/contents/$encodedPath?ref=$branch").openConnection() as HttpURLConnection)
    c.setRequestProperty("Authorization", "Bearer $token")
    c.setRequestProperty("Accept", "application/vnd.github+json")
    val status = c.responseCode; val stream = if (status in 200..299) c.inputStream else c.errorStream
    val raw = stream.bufferedReader().use { it.readText() }; c.disconnect()
    if (status !in 200..299) error("GitHub HTTP $status: §{raw.take(400)}")
    val json = JSONObject(raw)
    val bytes = android.util.Base64.decode(json.getString("content").replace("\\n", ""), android.util.Base64.DEFAULT)
    String(bytes, Charsets.UTF_8) to json.getString("sha")
}

private suspend fun githubPutFile(token: String, repo: String, branch: String, path: String, content: String) = withContext(Dispatchers.IO) {
    require(token.isNotBlank()) { "Set a GitHub token in Settings." }
    require(repo.matches(Regex("[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"))) { "Repository must be owner/repository." }
    val existing = try { githubGetFile(token, repo, branch, path).second } catch (_: Exception) { "" }
    val encodedPath = path.split("/").joinToString("/") { java.net.URLEncoder.encode(it, "UTF-8") }
    val c = (URL("https://api.github.com/repos/$repo/contents/$encodedPath").openConnection() as HttpURLConnection)
    c.requestMethod = "PUT"; c.doOutput = true
    c.setRequestProperty("Authorization", "Bearer $token")
    c.setRequestProperty("Accept", "application/vnd.github+json")
    c.setRequestProperty("Content-Type", "application/json")
    val body = JSONObject().put("message", "Update $path from Grok Build Android")
        .put("content", android.util.Base64.encodeToString(content.toByteArray(Charsets.UTF_8), android.util.Base64.NO_WRAP))
        .put("branch", branch)
    if (existing.isNotBlank()) body.put("sha", existing)
    c.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
    val status = c.responseCode; val stream = if (status in 200..299) c.inputStream else c.errorStream
    val raw = stream.bufferedReader().use { it.readText() }; c.disconnect()
    if (status !in 200..299) error("GitHub HTTP $status: §{raw.take(500)}")
}
