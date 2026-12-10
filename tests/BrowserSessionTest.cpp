#include "BrowserRuntime.h"
#include "BrowserWidget.h"
#include "BrowserExtensionsDialog.h"

#include <QApplication>
#include <QAction>
#include <QLabel>
#include <QMenu>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QPointer>
#include <QProcess>
#include <QPushButton>
#include <QTemporaryDir>
#include <QWebEngineProfile>
#include <QWebEngineView>
#include <cstdio>

#define CHECK_SESSION(expression) \
    do { \
        if (!(expression)) { \
            std::fprintf(stderr, "Session check failed at line %d: %s\n", __LINE__, #expression); \
            return 1; \
        } \
    } while (false)

int main(int argc, char **argv)
{
    QCoreApplication::setAttribute(Qt::AA_ShareOpenGLContexts);
    QApplication application(argc, argv);
    if (argc == 3 && QString::fromLocal8Bit(argv[1]) == "--restore") {
        BrowserSessionOptions childOptions;
        childOptions.contextId = "private-context-a";
        childOptions.persistentStoragePath = QString::fromLocal8Bit(argv[2]);
        BrowserWidget restored(childOptions);
        CHECK_SESSION(restored.activeView());
        CHECK_SESSION(restored.sessionError().isEmpty());
        CHECK_SESSION(restored.findChildren<QWebEngineView *>().size() == 2);
        return 0;
    }
    QTemporaryDir storage;
    CHECK_SESSION(storage.isValid());
    int configuredPages = 0;
    BrowserSessionOptions options;
    options.contextId = "private-context-a";
    options.persistentStoragePath = storage.path() + "/a";
    options.configurePage = [&configuredPages](QWebEnginePage *page) {
        ++configuredPages;
        page->setProperty("trustedConfigured", true);
    };
    QPointer<QWebEngineProfile> releasedProfile;
    {
        BrowserWidget browser(options);
        CHECK_SESSION(browser.sessionError().isEmpty());
        CHECK_SESSION(browser.activeView());
        CHECK_SESSION(browser.activeView()->page()->property("trustedConfigured").toBool());
        releasedProfile = browser.activeView()->page()->profile();
        CHECK_SESSION(releasedProfile->persistentCookiesPolicy() == QWebEngineProfile::ForcePersistentCookies);
        browser.navigate(QUrl("about:blank"));
        browser.findChild<QPushButton *>("browserNewTab")->click();
        CHECK_SESSION(configuredPages == 2);
        CHECK_SESSION(browser.saveSession());
        BrowserWidget duplicate(options);
        CHECK_SESSION(!duplicate.activeView());
        CHECK_SESSION(!duplicate.sessionError().isEmpty());
        BrowserSessionOptions other = options;
        other.contextId = "private-context-b";
        other.persistentStoragePath = storage.path() + "/b";
        BrowserWidget isolated(other);
        CHECK_SESSION(isolated.activeView());
        CHECK_SESSION(isolated.activeView()->page()->profile() != releasedProfile);
        browser.setCanvasPresentationEnabled(true);
        isolated.setCanvasPresentationEnabled(true);
        CHECK_SESSION(!browser.moveTabTo(browser.activeView(), &isolated));
    }
    CHECK_SESSION(releasedProfile.isNull());
    QProcess restarted;
    restarted.start(QCoreApplication::applicationFilePath(), {"--restore", options.persistentStoragePath});
    CHECK_SESSION(restarted.waitForFinished(15000));
    CHECK_SESSION(restarted.exitStatus() == QProcess::NormalExit && restarted.exitCode() == 0);
    {
        BrowserWidget restored(options);
        CHECK_SESSION(restored.activeView());
        CHECK_SESSION(restored.findChildren<QWebEngineView *>().size() == 2);
        CHECK_SESSION(restored.saveSession());
    }
    {
        auto wrong = options;
        wrong.contextId = "wrong-context";
        BrowserWidget rejected(wrong);
        CHECK_SESSION(!rejected.activeView());
        CHECK_SESSION(!rejected.sessionError().isEmpty());
    }
    QFile state(options.persistentStoragePath + "/session.json");
    CHECK_SESSION(state.open(QIODevice::WriteOnly));
    CHECK_SESSION(state.resize(8 * 1024 * 1024 + 1));
    state.close();
    {
        BrowserWidget bounded(options);
        CHECK_SESSION(bounded.activeView());
        CHECK_SESSION(!bounded.sessionError().isEmpty());
        CHECK_SESSION(bounded.findChildren<QWebEngineView *>().size() == 1);
    }
    {
        BrowserWidget temporary;
        CHECK_SESSION(temporary.activeView());
        CHECK_SESSION(temporary.activeView()->page()->profile()->persistentCookiesPolicy()
            == QWebEngineProfile::NoPersistentCookies);
        CHECK_SESSION(temporary.saveSession());
    }
    {
        BrowserSessionOptions restrictedOptions;
        restrictedOptions.contextId = "restricted-native-network";
        restrictedOptions.allowExtensionInstallation = false;
        BrowserWidget restricted(restrictedOptions);
        CHECK_SESSION(restricted.activeView());
        restricted.findChild<QPushButton *>("browserExtensions")->click();
        CHECK_SESSION(!restricted.findChild<BrowserExtensionsDialog *>());
        CHECK_SESSION(restricted.findChild<QLabel *>("browserStatus")->text().contains("not authorized"));
        CHECK_SESSION(restricted.findChild<QPushButton *>("browserInstallExtension")->isHidden());
    }
    return 0;
}
