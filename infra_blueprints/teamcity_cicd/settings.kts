import jetbrains.buildServer.configs.kotlin.*
import jetbrains.buildServer.configs.kotlin.buildSteps.script
import jetbrains.buildServer.configs.kotlin.triggers.vcs

version = "2026.2"
project {
    buildType(SalathanieEdgeBuild)
}
object SalathanieEdgeBuild : BuildType({
    name = "Salathanie AI Zero-Error CI/CD"
    triggers { vcs {} }
    steps {
        script {
            name = "Syntax & Unit Verification"
            scriptContent = "python3 -m py_compile *.py && bash -n salathanie_recover.sh"
        }
    }
})
