// SPDX-License-Identifier: AGPL-3.0-only
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using Microsoft.Win32;
using Path = System.IO.Path;

[assembly: AssemblyTitle("Primera 3D")]
[assembly: AssemblyVersion("0.2.1.0")]
[assembly: AssemblyProduct("Primera 3D")]

sealed class Client {
    public string portableZipSha256 { get; set; }
    public Dictionary<string, string> sha256 { get; set; }
    public const string Folder = "byond-516.1694";
    public const string Url = "https://www.byond.com/download/build/516/516.1694_byond.zip";

    public static Client Read() {
        return new JavaScriptSerializer().Deserialize<Client>(File.ReadAllText("compatibility.json"));
    }

    static bool Match(string path, string expected) {
        using (var file = File.OpenRead(path))
        using (var hash = SHA256.Create())
            return BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "")
                .Equals(expected, StringComparison.OrdinalIgnoreCase);
    }

    public bool Compatible(string bin) {
        if (String.IsNullOrWhiteSpace(bin)) return false;
        try {
            return new[] {"dreamseeker.exe", "byondcore.dll", "byondwin.dll"}.All(name =>
                File.Exists(Path.Combine(bin, name)) && Match(Path.Combine(bin, name), sha256[name]));
        } catch (IOException) { return false; }
          catch (UnauthorizedAccessException) { return false; }
          catch (ArgumentException) { return false; }
    }

    public string Find() {
        var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        // Respect a deliberate selection. Otherwise check BYOND's default
        // x86 installation first, including systems with relocated Program Files.
        var folders = new List<string> { Environment.GetEnvironmentVariable("PRIMERA_BYOND_BIN") };
        if (File.Exists("byond-path.txt")) folders.Add(File.ReadLines("byond-path.txt").FirstOrDefault());
        var roots = new[] { Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
            Environment.GetEnvironmentVariable("ProgramFiles(x86)"),
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
            Environment.GetEnvironmentVariable("ProgramW6432"), local, Path.Combine(local, "Programs") };
        folders.AddRange(roots.Where(r => !String.IsNullOrEmpty(r)).Select(r => Path.Combine(r, @"BYOND\bin")));
        folders.Add(Path.Combine(Folder, "bin"));
        folders.Add(@"byond\bin");
        folders.AddRange((Environment.GetEnvironmentVariable("PATH") ?? "").Split(';'));
        return FirstCompatible(folders);
    }

    public string FirstCompatible(IEnumerable<string> folders) {
        var found = folders.Distinct(StringComparer.OrdinalIgnoreCase).FirstOrDefault(Compatible);
        return found == null ? null : Path.GetFullPath(found);
    }

    // The caller owns a fresh temporary directory beside the installation.
    // A cancelled or invalid transfer must never replace an existing client.
    public string Install(string staging) {
        string archive = Path.Combine(staging, "client.zip");
        if (!Match(archive, portableZipSha256))
            throw new InvalidDataException("Контрольная сумма архива BYOND не совпала. Загрузка отменена.");
        ZipFile.ExtractToDirectory(archive, staging);
        string source = Path.Combine(staging, "byond");
        if (!Compatible(Path.Combine(source, "bin")))
            throw new InvalidDataException("В архиве нет совместимого клиента BYOND.");
        Directory.Move(source, Folder);
        return Path.GetFullPath(Path.Combine(Folder, "bin"));
    }

    public static string Host(string input) {
        return Regex.Replace(input.Trim(), "^byond://", "", RegexOptions.IgnoreCase);
    }

    public static bool Valid(string host) {
        var match = Regex.Match(host, @"\A([A-Za-z0-9.-]+)(?::([0-9]{1,5}))?\z");
        if (!match.Success || Uri.CheckHostName(match.Groups[1].Value) == UriHostNameType.Unknown) return false;
        int port = match.Groups[2].Success ? Int32.Parse(match.Groups[2].Value) : 1;
        return port > 0 && port <= 65535;
    }

    public ProcessStartInfo StartInfo(string bin, string host) {
        if (!Valid(host) || !Compatible(bin)) throw new InvalidDataException("Проверьте адрес сервера и версию BYOND.");
        string helper = Path.GetFullPath(@"bin\launch.exe");
        string mod = Path.GetFullPath(@"bin\scene_probe.dll");
        if (!File.Exists(helper) || !File.Exists(mod)) throw new FileNotFoundException("Не хватает файлов мода. Повторите установку.");
        var info = new ProcessStartInfo(helper, "\"" + Path.Combine(bin, "dreamseeker.exe") +
            "\" \"" + mod + "\" byond://" + host) { UseShellExecute = false, CreateNoWindow = true };
        foreach (var pair in new Dictionary<string,string> {
            {"NATIVE_LOG","scene-probe.log"}, {"NATIVE_SNAPSHOT","scene.bin"},
            {"NATIVE_TEXTURE","native-texture.bmp"}, {"NATIVE_FRAME","native-frame.bmp"}, {"VOLUME_LOG","volume.log"}
        }) info.EnvironmentVariables["PRIMERA_" + pair.Key] = Path.GetFullPath(Path.Combine("bin", pair.Value));
        info.EnvironmentVariables["PRIMERA_MODEL_INI"] = Path.GetFullPath("structure-models.ini");
        return info;
    }
}

sealed class Launcher {
    readonly Window window;
    readonly Client client;
    readonly TextBox address;
    readonly CheckBox models, face;
    readonly ListBox history;
    string bin;
    bool busy;
    WebClient download;

    T Ui<T>(string name) where T : class { return (T)window.FindName(name); }
    Button Button(string name) { return Ui<Button>(name); }
    void Tell(string text) {
        Ui<TextBlock>("Notice").Text = text;
        Ui<TextBlock>("Notice").ToolTip = text.Length == 0 ? null : text;
    }

    public static Window Layout() {
        using (var source = Assembly.GetExecutingAssembly().GetManifestResourceStream("Launcher.xaml")) {
            var result = (Window)XamlReader.Load(source);
            Skyline.Paint((Canvas)result.FindName("Scene"));
            ((TextBlock)result.FindName("VersionLabel")).Text = "v" +
                Assembly.GetExecutingAssembly().GetName().Version.ToString(3);
            return result;
        }
    }

    public Launcher(Window form, Client manifest) {
        client = manifest;
        window = form;
        address = Ui<TextBox>("Address");
        models = Ui<CheckBox>("Models");
        face = Ui<CheckBox>("Face");
        history = Ui<ListBox>("History");
        var menu = Ui<Popup>("Menu");
        var sky = Ui<Grid>("Sky");
        sky.MouseLeftButtonDown += (s,e) => { if (e.ButtonState == MouseButtonState.Pressed) window.DragMove(); };
        Button("Minimize").Click += (s,e) => window.WindowState = WindowState.Minimized;
        Button("Quit").Click += (s,e) => window.Close();
        window.Closing += (s,e) => {
            if (download != null) { e.Cancel = true; download.CancelAsync(); closeRequested = true; }
        };
        window.KeyDown += (s,e) => { if (e.Key == Key.Escape) window.Close(); };
        Button("Browse").Click += (s,e) => Browse();
        Button("Download").Click += async (s,e) => await Download();
        Button("Connect").Click += async (s,e) => await Connect();
        address.TextChanged += (s,e) => {
            string trimmed = Client.Host(address.Text);
            if (trimmed != address.Text) {
                address.Text = trimmed;
                address.CaretIndex = trimmed.Length;
            }
            Ui<TextBlock>("Example").Visibility = trimmed.Length == 0 ? Visibility.Visible : Visibility.Hidden;
        };
        Button("Recent").Click += (s,e) => { menu.IsOpen = true; history.Focus(); };
        history.SelectionChanged += (s,e) => {
            if (history.SelectedItem == null) return;
            address.Text = (string)history.SelectedItem;
            menu.IsOpen = false;
            history.SelectedIndex = -1;
            address.Focus();
            address.SelectAll();
        };
        if (File.Exists("servers.txt"))
            foreach (string host in File.ReadLines("servers.txt").Select(Client.Host).Where(Client.Valid).Distinct().Take(10))
                history.Items.Add(host);
        Button("Recent").Visibility = history.Items.Count == 0 ? Visibility.Collapsed : Visibility.Visible;
        if (history.Items.Count != 0) address.Text = (string)history.Items[0];
        if (File.Exists("structure-models.ini")) {
            string config = File.ReadAllText("structure-models.ini");
            models.IsChecked = !Regex.IsMatch(config, @"(?im)^\s*Enabled\s*=\s*0\s*$");
            face.IsChecked = Regex.IsMatch(config, @"(?im)^\s*FacePlayer\s*=\s*1\s*$");
        }
        Busy(true);
        window.ContentRendered += async (s,e) => {
            try { SetClient(await Task.Run(() => client.Find())); }
            catch (Exception err) { Busy(false); Tell(err.Message); }
            address.Focus();
            address.SelectAll();
        };
    }

    public void SetClient(string folder) {
        bin = folder;
        Tell("");
        Busy(false);
    }

    void Busy(bool value) {
        busy = value;
        address.IsEnabled = models.IsEnabled = Button("Browse").IsEnabled = Button("Download").IsEnabled =
            Button("Recent").IsEnabled = Button("Connect").IsEnabled = !value;
        Ui<TextBlock>("Action").Text = value ? "Подождите…" : "Подключиться";
        if (value) return;
        bool ready = bin != null;
        Button("Connect").IsEnabled = ready;
        Ui<TextBlock>("ClientStatus").Text = ready ? "Клиент готов" : "Клиент не найден";
        Ui<System.Windows.Shapes.Ellipse>("Indicator").Fill = ready ? Brushes.Turquoise : Brushes.SandyBrown;
        Button("Download").Visibility = ready ? Visibility.Collapsed : Visibility.Visible;
        Button("Browse").Content = ready ? "Сменить…" : "Выбрать…";
        if (!ready) Tell("Выберите dreamseeker.exe или скачайте BYOND с www.byond.com (8,2 МБ). Клиент сохранится в папке мода.");
    }

    void Browse() {
        var pick = new OpenFileDialog { Title = "Выберите клиент BYOND 516.1694", Filter = "DreamSeeker|dreamseeker.exe" };
        if (pick.ShowDialog(window) != true) return;
        string folder = Path.GetDirectoryName(pick.FileName);
        if (!client.Compatible(folder)) { Tell("Нужен BYOND 516.1694 x86. В этой папке другой клиент или не хватает файлов."); return; }
        SetClient(folder);
        try { File.WriteAllText("byond-path.txt", folder, Encoding.UTF8); Tell(""); }
        catch (Exception err) { Tell(err.Message); }
    }

    bool closeRequested;
    async Task Download() {
        if (busy) return;
        if (Directory.Exists(Client.Folder)) {
            Tell("Папка byond-516.1694 уже существует. Проверьте её содержимое или выберите другой клиент.");
            return;
        }
        Busy(true);
        string temp = Path.GetFullPath(".byond-" + Guid.NewGuid().ToString("N"));
        string error = "";
        try {
            Directory.CreateDirectory(temp);
            using (download = new WebClient()) {
                ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
                Tell("Соединение с www.byond.com…");
                download.DownloadProgressChanged += (s,e) => Tell("Загрузка BYOND   " + e.ProgressPercentage + "%");
                await download.DownloadFileTaskAsync(new Uri(Client.Url), Path.Combine(temp, "client.zip"));
                Tell("Проверка и распаковка BYOND…");
                bin = await Task.Run(() => client.Install(temp));
            }
        } catch (InvalidDataException err) { error = err.Message; }
          catch (Exception) { error = "Не удалось установить BYOND. Проверьте подключение и доступ к папке мода или выберите клиент вручную."; }
        finally {
            download = null;
            try { if (Directory.Exists(temp)) Directory.Delete(temp, true); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
            Busy(false);
            Tell(error);
            if (closeRequested) window.Close();
        }
    }

    async Task Connect() {
        if (busy) return;
        if (bin == null) { Busy(false); return; }
        string host = Client.Host(address.Text);
        if (!Client.Valid(host)) {
            Tell("Укажите адрес сервера, например game.example.com:1337.");
            address.Focus();
            return;
        }
        Busy(true);
        Tell("Запуск DreamSeeker…");
        try {
            var start = client.StartInfo(bin, host);
            File.WriteAllLines("structure-models.ini", new[] { "[Models]", "Enabled=" + (models.IsChecked == true ? 1 : 0),
                "FacePlayer=" + (face.IsChecked == true ? 1 : 0) }, Encoding.ASCII);
            var list = new[] { host }.Concat(history.Items.Cast<string>()).Distinct().Take(10);
            File.WriteAllLines("servers.txt", list.Select(x => "byond://" + x), Encoding.ASCII);
            int code = await Task.Run(() => {
                using (var child = Process.Start(start)) { child.WaitForExit(); return child.ExitCode; }
            });
            if (code == 0) { window.Close(); return; }
            Tell("Не удалось запустить мод (код " + code + "). Закройте открывшийся клиент и проверьте установку.");
        } catch (Exception err) { Tell(err.Message); }
        Busy(false);
    }

    [STAThread]
    public static void Main() {
        try {
            Directory.SetCurrentDirectory(AppDomain.CurrentDomain.BaseDirectory);
            if (!File.Exists("compatibility.json") && File.Exists(@"..\compatibility.json"))
                Directory.SetCurrentDirectory("..");
            var app = new Application();
            var window = Layout();
            double scale = Math.Min(1, Math.Min(SystemParameters.WorkArea.Height / window.Height,
                                               SystemParameters.WorkArea.Width / window.Width));
            window.Width *= scale;
            window.Height *= scale;
            new Launcher(window, Client.Read());
            app.Run(window);
        } catch (Exception err) {
            MessageBox.Show("Проверьте установку Primera 3D.\n\n" + err.Message, "Primera 3D", MessageBoxButton.OK, MessageBoxImage.Error);
        }
    }
}
