use clap::Parser;

fn main() -> std::process::ExitCode {
    match apriori_window::cli::run(apriori_window::cli::Cli::parse()) {
        Ok(()) => std::process::ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("error: {error}");
            std::process::ExitCode::FAILURE
        }
    }
}
