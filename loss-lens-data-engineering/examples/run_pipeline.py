from loss_lens_data.pipeline.runner import run_pipeline


if __name__ == "__main__":
    result = run_pipeline("config/pipeline.yaml")
    print(result["run_id"])
