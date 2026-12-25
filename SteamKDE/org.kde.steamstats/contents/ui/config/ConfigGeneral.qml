import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid 2.0

ColumnLayout {
    spacing: Kirigami.Units.largeSpacing

    Kirigami.Heading {
        level: 2
        text: "Steam access"
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 2
        columnSpacing: Kirigami.Units.largeSpacing
        rowSpacing: Kirigami.Units.smallSpacing

        Controls.Label { text: "Username (vanity URL):" }
        Controls.TextField {
            Layout.fillWidth: true
            placeholderText: "e.g. yourvanityname"
            text: Plasmoid.configuration.steamUsername
            onTextChanged: Plasmoid.configuration.steamUsername = text
        }

        Controls.Label { text: "Steam API key:" }
        Controls.TextField {
            Layout.fillWidth: true
            placeholderText: "steamcommunity.com/dev/apikey"
            echoMode: TextInput.Password
            text: Plasmoid.configuration.steamApiKey
            onTextChanged: Plasmoid.configuration.steamApiKey = text
        }

        Controls.Label { text: "SteamGridDB key (optional):" }
        Controls.TextField {
            Layout.fillWidth: true
            placeholderText: "For cover images"
            echoMode: TextInput.Password
            text: Plasmoid.configuration.sgdbApiKey
            onTextChanged: Plasmoid.configuration.sgdbApiKey = text
        }
    }

    Controls.Label {
        Layout.fillWidth: true
        text: "Your Steam profile must be public. Without a SteamGridDB key, the default cover is shown."
        font.pointSize: Kirigami.Theme.smallFont.pointSize
        opacity: 0.7
        wrapMode: Text.WordWrap
    }

    Kirigami.Separator { Layout.fillWidth: true }

    Kirigami.Heading {
        level: 2
        text: "Display"
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 2
        columnSpacing: Kirigami.Units.largeSpacing
        rowSpacing: Kirigami.Units.smallSpacing

        Controls.Label { text: "Update interval (min):" }
        Controls.SpinBox {
            from: 5; to: 1440
            value: Plasmoid.configuration.updateInterval
            onValueChanged: Plasmoid.configuration.updateInterval = value
        }

        Controls.Label { text: "Number of games:" }
        Controls.SpinBox {
            from: 3; to: 10
            value: Plasmoid.configuration.maxGames
            onValueChanged: Plasmoid.configuration.maxGames = value
        }
    }

    Controls.CheckBox {
        text: "Show cover images"
        checked: Plasmoid.configuration.showCovers
        onCheckedChanged: Plasmoid.configuration.showCovers = checked
    }
}
