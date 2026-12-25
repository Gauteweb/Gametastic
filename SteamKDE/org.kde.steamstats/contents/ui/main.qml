import QtQuick 2.15
import Qt.labs.platform 1.1
import org.kde.plasma.plasmoid 2.0
import org.kde.plasma.plasma5support as Plasma5Support

PlasmoidItem {
    id: root

    property var steamData: null
    property bool loading: false

    preferredRepresentation: fullRepresentation

    fullRepresentation: FullRepresentation {
        steamData: root.steamData
        loading: root.loading
        showCovers: Plasmoid.configuration.showCovers
        onRefreshRequested: root.loadData()
    }

    compactRepresentation: CompactRepresentation {
        steamData: root.steamData
        onExpandRequested: root.expanded = !root.expanded
    }

    // Runs steam_backend.py and reads JSON directly from stdout.
    // (The old solution generated a SteamData.qml file, but the QML cache
    // in plasmashell never picked up changes to the file, so the "Refresh"
    // button did not work.)
    Plasma5Support.DataSource {
        id: backend

        engine: "executable"
        connectedSources: []

        onNewData: (sourceName, data) => {
            backend.disconnectSource(sourceName)
            root.loading = false

            var d = data
            // Some Plasma versions nest the data under the source name
            if (d && d.stdout === undefined && d[sourceName] !== undefined)
                d = d[sourceName]
            if (!d)
                return

            var exitCode = Number(d["exit code"])
            var stdout = (d["stdout"] || "").trim()
            if (exitCode === 0 && stdout.length > 0) {
                try {
                    root.steamData = JSON.parse(stdout)
                } catch (e) {
                    console.log("Gametastic: could not parse JSON from backend: " + e)
                }
            } else {
                console.log("Gametastic: backend failed (exit " + exitCode + "): "
                    + (d["stderr"] || "").trim())
            }
        }
    }

    // Refresh automatically every "updateInterval" minutes (from the settings).
    // The timer restarts automatically when the interval changes in the settings.
    // loadData() has its own guard (if (loading)) that prevents overlapping runs.
    Timer {
        id: refreshTimer
        interval: (Plasmoid.configuration.updateInterval > 0
            ? Plasmoid.configuration.updateInterval : 60) * 60 * 1000
        running: true
        repeat: true
        onTriggered: root.loadData()
    }

    function backendPath() {
        var url = Qt.resolvedUrl("../code/steam_backend.py").toString()
        return url.indexOf("file://") === 0 ? url.substring(7) : url
    }

    // Show the last cached data immediately while the backend runs
    function loadCachedData() {
        var path = StandardPaths.writableLocation(StandardPaths.HomeLocation)
            + "/.cache/steamstats/data.json"
        var xhr = new XMLHttpRequest()
        xhr.open("GET", "file://" + path)
        xhr.onreadystatechange = function() {
            if (xhr.readyState === XMLHttpRequest.DONE && xhr.responseText) {
                try {
                    root.steamData = JSON.parse(xhr.responseText)
                } catch (e) {
                    // No valid cache — ignore
                }
            }
        }
        xhr.send()
    }

    function loadData() {
        if (loading)
            return
        loading = true
        backend.connectSource("python3 " + backendPath())
    }

    Component.onCompleted: {
        loadCachedData()
        loadData()
    }
}
