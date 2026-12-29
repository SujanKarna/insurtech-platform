package com.insurtech.backend.common.exception;


import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = GlobalExceptionHandlerTest.TestExceptionController.class)
@Import({
        GlobalExceptionHandler.class,
        GlobalExceptionHandlerTest.TestExceptionController.class}
)
public class GlobalExceptionHandlerTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void shouldReturnNotFoundForUnknownEndpoint() throws Exception{
        mockMvc.perform(get("/api/v1/does-not-exist"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404))
                .andExpect(jsonPath("$.error").value("Not Found"))
                .andExpect(jsonPath("$.message").value(
                        "The requested resource was not found."))
                .andExpect(jsonPath("$.path").value("/api/v1/does-not-exist"))
                .andExpect(jsonPath("$.timestamp").exists());

    }

    @Test
    void shouldReturnInternalServerErrorForUnexpectedException() throws Exception{
        mockMvc.perform(get("/test/exception"))
                .andExpect(status().isInternalServerError())
                .andExpect(jsonPath("$.status").value(500))
                .andExpect(jsonPath("$.error").value("Internal Server Error"))
                .andExpect(jsonPath("$.message").value(
                        "An unexpected error occurred. Please try again later."))
                .andExpect(jsonPath("$.path").value("/test/exception"))
                .andExpect(jsonPath("$.timestamp").exists());
    }

    @RestController
    public static class TestExceptionController{
        @GetMapping("/test/exception")
        public String throwException(){
            throw new IllegalStateException("Simulated internal failure");
        }

    }
}
